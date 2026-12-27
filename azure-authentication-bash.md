# Authenticating to Azure from Bash (Linux automation)

Based on Microsoft Learn documentation (links at the end).

## Which one should I use?

| Where the script runs | Use | Stored secret? |
|---|---|---|
| Azure VM, Container Instance, etc. | [1. Managed identity](#1-managed-identity) | None |
| On-prem / other-cloud server with Azure Arc | [2. Arc managed identity](#2-azure-arc-managed-identity) | None |
| GitHub Actions, Kubernetes, other OIDC provider | [3. Workload identity federation](#3-workload-identity-federation-oidc) | None |
| Any other Linux host | [4. Service principal + certificate](#4-service-principal--certificate) | Private key |
| Any other Linux host, certificate not possible | [5. Service principal + secret](#5-service-principal--client-secret) | Password |
| No Azure CLI available | [6. REST with curl](#6-rest-api-with-curl-no-azure-cli) | Depends on identity |
| A person at a terminal | [7. Interactive / device code](#7-interactive--device-code-not-for-automation) | n/a |

**Do not use `az login --user ... --password ...` in automation.** Microsoft
requires MFA for user identities in Azure CLI, which breaks unattended logins.
Service principals and managed identities are not affected.

Authentication only proves who you are. Every identity below also needs an
**Azure RBAC role** (authorization) on the resources it touches:

```bash
az role assignment create \
  --assignee-object-id "$PRINCIPAL_OBJECT_ID" \
  --assignee-principal-type ServicePrincipal \
  --role "Reader" \
  --scope "/subscriptions/$AZURE_SUBSCRIPTION_ID/resourceGroups/$RESOURCE_GROUP"
```

## Conventions

- "Setup" blocks are run once by an administrator who is already signed in.
- "Script" blocks are the unattended part. Set the variables they check first.
- `AZURE_CONFIG_DIR` points at a temporary directory so that parallel jobs do not
  share a login and cached tokens are deleted on exit.

---

## 1. Managed identity

Azure creates and rotates the credential; you never see it. **Best choice when
the script runs on Azure.** Any process on the VM can use the VM's identity.

- **System-assigned**: tied to one resource and deleted with it.
- **User-assigned**: standalone and can be shared by several resources.

Setup (system-assigned, on a VM):

```bash
az vm identity assign --resource-group "$RESOURCE_GROUP" --name "$VM_NAME"
```

Script (run on the VM):

```bash
#!/usr/bin/env bash
set -euo pipefail

AZURE_CONFIG_DIR="$(mktemp -d)"; export AZURE_CONFIG_DIR
trap 'rm -rf "$AZURE_CONFIG_DIR"' EXIT

if [[ -n "${AZURE_CLIENT_ID:-}" ]]; then
  # User-assigned (--object-id or --resource-id also work)
  az login --identity --client-id "$AZURE_CLIENT_ID" --output none
else
  # System-assigned
  az login --identity --output none
fi

az account show --output table
```

## 2. Azure Arc managed identity

Gives a non-Azure Linux server a managed identity. The local endpoint returns
the path of a protected challenge file, which you read and send back. Run as
root or as a member of the `himds` group.

Script (run on the Arc-enabled server; needs `curl` and `jq`):

```bash
#!/usr/bin/env bash
set -euo pipefail

: "${AZURE_SUBSCRIPTION_ID:?}"
endpoint="http://127.0.0.1:40342/metadata/identity/oauth2/token"
url="${endpoint}?api-version=2019-11-01&resource=https%3A%2F%2Fmanagement.azure.com"

# The first call is expected to return 401 with the challenge file path
challenge_file="$(curl -s -D - -o /dev/null -H Metadata:true "$url" |
  grep -i '^www-authenticate' | cut -d= -f2 | tr -d '[:cntrl:]')"
challenge="$(cat "$challenge_file")"

token="$(curl -sS --fail -H Metadata:true \
  -H @<(printf 'Authorization: Basic %s' "$challenge") "$url" |
  jq -er .access_token)"

curl -sS --fail -H @<(printf 'Authorization: Bearer %s' "$token") \
  "https://management.azure.com/subscriptions/${AZURE_SUBSCRIPTION_ID}/resourcegroups?api-version=2021-04-01" |
  jq -r '.value[].name'
```

## 3. Workload identity federation (OIDC)

Azure trusts a short-lived token issued by another provider (GitHub, Kubernetes,
and so on), so there is no Azure secret to store. **Best choice for CI/CD.**

Setup (GitHub example):

```bash
#!/usr/bin/env bash
set -euo pipefail

app_id="$(az ad app create --display-name my-ci-app --query appId -o tsv)"
az ad sp create --id "$app_id"
# Then assign an RBAC role to the service principal (see the top of this file).

cat > credential.json <<'EOF'
{
  "name": "github-main",
  "issuer": "https://token.actions.githubusercontent.com",
  "subject": "repo:OWNER@OWNER_ID/REPO@REPO_ID:ref:refs/heads/main",
  "audiences": ["api://AzureADTokenExchange"]
}
EOF
az ad app federated-credential create --id "$app_id" --parameters credential.json
```

The `subject` must match the token exactly:

- Repos created, renamed or transferred since **15 July 2026**, or opted in: the
  immutable format shown above.
- Older repos that have not opted in: `repo:OWNER/REPO:ref:refs/heads/main`.

Script:

```bash
#!/usr/bin/env bash
set -euo pipefail

: "${AZURE_CLIENT_ID:?}" "${AZURE_TENANT_ID:?}" "${AZURE_SUBSCRIPTION_ID:?}"
AZURE_CONFIG_DIR="$(mktemp -d)"; export AZURE_CONFIG_DIR
trap 'rm -rf "$AZURE_CONFIG_DIR"' EXIT

if [[ -n "${AZURE_FEDERATED_TOKEN_FILE:-}" ]]; then
  # Kubernetes / AKS workload identity mounts the token as a file
  oidc_token="$(cat "$AZURE_FEDERATED_TOKEN_FILE")"
else
  # GitHub Actions: the job needs "permissions: id-token: write"
  : "${ACTIONS_ID_TOKEN_REQUEST_URL:?}" "${ACTIONS_ID_TOKEN_REQUEST_TOKEN:?}"
  oidc_token="$(curl -sS --fail \
    -H @<(printf 'Authorization: bearer %s' "$ACTIONS_ID_TOKEN_REQUEST_TOKEN") \
    "${ACTIONS_ID_TOKEN_REQUEST_URL}&audience=api://AzureADTokenExchange" |
    jq -er .value)"
fi

az login --service-principal \
  --username "$AZURE_CLIENT_ID" \
  --tenant "$AZURE_TENANT_ID" \
  --federated-token "$oidc_token" \
  --output none
az account set --subscription "$AZURE_SUBSCRIPTION_ID"

az account show --output table
```

In GitHub workflows, the `azure/login` action does the same thing for you.

## 4. Service principal + certificate

An application identity that proves itself with a private key. Microsoft
recommends this over a client secret.

Setup:

```bash
# Prints the path of the generated PEM in "fileWithCertAndPrivateKey"
az ad sp create-for-rbac \
  --name my-automation-sp \
  --role "Reader" \
  --scopes "/subscriptions/$AZURE_SUBSCRIPTION_ID/resourceGroups/$RESOURCE_GROUP" \
  --create-cert
# Move that PEM somewhere safe, then: chmod 600 <file>
```

Script:

```bash
#!/usr/bin/env bash
set -euo pipefail

: "${AZURE_CLIENT_ID:?}" "${AZURE_TENANT_ID:?}" "${AZURE_SUBSCRIPTION_ID:?}"
: "${AZURE_CLIENT_CERTIFICATE_PATH:?}"   # PEM with private key AND certificate
AZURE_CONFIG_DIR="$(mktemp -d)"; export AZURE_CONFIG_DIR
trap 'rm -rf "$AZURE_CONFIG_DIR"' EXIT

# Fail early if the certificate expires within 7 days
openssl x509 -checkend 604800 -noout -in "$AZURE_CLIENT_CERTIFICATE_PATH"

az login --service-principal \
  --username "$AZURE_CLIENT_ID" \
  --tenant "$AZURE_TENANT_ID" \
  --certificate "$AZURE_CLIENT_CERTIFICATE_PATH" \
  --output none
az account set --subscription "$AZURE_SUBSCRIPTION_ID"

az account show --output table
```

`.pfx`/`.p12` files must be converted first:

```bash
(umask 077; openssl pkcs12 -in cert.pfx -clcerts -nodes -out cert.pem)
```

## 5. Service principal + client secret

The simplest option that works anywhere, but the secret can leak and expires, so
you have to store and rotate it.

Setup:

```bash
# The password is shown only once: put it straight into your secret store
az ad sp create-for-rbac \
  --name my-automation-sp \
  --role "Reader" \
  --scopes "/subscriptions/$AZURE_SUBSCRIPTION_ID/resourceGroups/$RESOURCE_GROUP"
```

Script:

```bash
#!/usr/bin/env bash
set -euo pipefail

: "${AZURE_CLIENT_ID:?}" "${AZURE_TENANT_ID:?}" "${AZURE_SUBSCRIPTION_ID:?}"
: "${AZURE_CLIENT_SECRET_FILE:?}"        # file with mode 600, never in git
AZURE_CONFIG_DIR="$(mktemp -d)"; export AZURE_CONFIG_DIR
trap 'rm -rf "$AZURE_CONFIG_DIR"' EXIT

# "--password=" (with =) is needed in case the secret starts with "-".
# The secret is briefly visible in the process list; on shared hosts prefer
# a certificate.
az login --service-principal \
  --username "$AZURE_CLIENT_ID" \
  --tenant "$AZURE_TENANT_ID" \
  --password="$(cat "$AZURE_CLIENT_SECRET_FILE")" \
  --output none
az account set --subscription "$AZURE_SUBSCRIPTION_ID"

az account show --output table
```

## 6. REST API with curl (no Azure CLI)

This is not a separate identity type. It gets a token directly for the
identities above, which suits minimal containers. Needs `curl` and `jq`.

```bash
#!/usr/bin/env bash
set -euo pipefail

: "${AZURE_SUBSCRIPTION_ID:?}"

token_from_managed_identity() {   # Azure VM only (IMDS)
  local args=(--data-urlencode "resource=https://management.azure.com/")
  if [[ -n "${AZURE_CLIENT_ID:-}" ]]; then
    args+=(--data-urlencode "client_id=${AZURE_CLIENT_ID}")
  fi
  curl -sS --fail --noproxy '*' --retry 5 -G -H "Metadata: true" "${args[@]}" \
    "http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01" |
    jq -er .access_token
}

token_from_client_secret() {      # OAuth 2.0 client credentials flow
  : "${AZURE_CLIENT_ID:?}" "${AZURE_TENANT_ID:?}" "${AZURE_CLIENT_SECRET_FILE:?}"
  # <(...) keeps the secret out of the process list
  curl -sS --fail \
    --data-urlencode "grant_type=client_credentials" \
    --data-urlencode "client_id=${AZURE_CLIENT_ID}" \
    --data-urlencode "scope=https://management.azure.com/.default" \
    --data-urlencode "client_secret@"<(printf '%s' "$(cat "$AZURE_CLIENT_SECRET_FILE")") \
    "https://login.microsoftonline.com/${AZURE_TENANT_ID}/oauth2/v2.0/token" |
    jq -er .access_token
}

if [[ -n "${AZURE_CLIENT_SECRET_FILE:-}" ]]; then
  token="$(token_from_client_secret)"
else
  token="$(token_from_managed_identity)"
fi

curl -sS --fail -H @<(printf 'Authorization: Bearer %s' "$token") \
  "https://management.azure.com/subscriptions/${AZURE_SUBSCRIPTION_ID}/resourcegroups?api-version=2021-04-01" |
  jq -r '.value[].name'
```

Tokens expire (`expires_in` is in seconds), so long-running scripts must request
a new one.

## 7. Interactive / device code (not for automation)

For one-off setup and testing. A person must complete the sign-in and MFA.

```bash
az login --tenant "$AZURE_TENANT_ID"                     # opens a browser
az login --tenant "$AZURE_TENANT_ID" --use-device-code   # SSH / headless host
```

Some organizations block device code flow with Conditional Access. Azure Cloud
Shell signs you in automatically.

---

## Security checklist

- Prefer credentials you do not have to store: managed identity or federation.
- Assign the least-privileged role at the narrowest scope.
- Never commit secrets or PEM files; add `*.pem` and `*.pfx` to `.gitignore`.
- Do not use `set -x` around login commands, because it prints secrets to logs.

## Sources

- [Authenticate to Azure using Azure CLI](https://learn.microsoft.com/cli/azure/authenticate-azure-cli)
- [Sign in with a managed identity](https://learn.microsoft.com/cli/azure/authenticate-azure-cli-managed-identity)
- [Sign in with a service principal](https://learn.microsoft.com/cli/azure/authenticate-azure-cli-service-principal)
- [Certificate-based service principals](https://learn.microsoft.com/cli/azure/azure-cli-sp-tutorial-3)
- [Impact of MFA on automation](https://learn.microsoft.com/cli/azure/authenticate-azure-cli-mfa)
- [Managed identity on Arc-enabled servers](https://learn.microsoft.com/azure/azure-arc/servers/managed-identity-authentication)
- [Configure an app to trust an external identity provider](https://learn.microsoft.com/entra/workload-id/workload-identity-federation-create-trust)
- [GitHub immutable subjects](https://learn.microsoft.com/entra/workload-id/workload-identities-github-immutable-subjects)
- [Get a managed identity token on a VM](https://learn.microsoft.com/entra/identity/managed-identities-azure-resources/how-to-use-vm-token)
- [OAuth 2.0 client credentials flow](https://learn.microsoft.com/entra/identity-platform/v2-oauth2-client-creds-grant-flow)
