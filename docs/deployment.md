# Deployment

`main` deploys to **Azure Container Apps** through `.github/workflows/cd.yml` once CI passes on it.
Each deploy waits for a reviewer to approve it on the `production` GitHub environment.
The image is built inside Azure Container Registry (`az acr build`), so the GitHub runner holds no
registry or Azure password: it signs in with OIDC federation.

Until the variables below exist, the CD job is skipped.

## One-time Azure setup

Run with the Azure CLI, signed in to the team subscription. Replace the names as needed.

```bash
RG=group8-rg LOC=uaenorth ACR=group8acr APP=masar ENV=group8-env REPO=Chirudeva-Reddy/tecoholic-group8

az group create -n $RG -l $LOC
az acr create -g $RG -n $ACR --sku Basic
az containerapp env create -g $RG -n $ENV -l $LOC
az containerapp create -g $RG -n $APP --environment $ENV \
  --image mcr.microsoft.com/k8se/quickstart:latest \
  --target-port 8000 --ingress external \
  --registry-server $ACR.azurecr.io --registry-identity system \
  --system-assigned
```

The app reaches Foundry through `DefaultAzureCredential`, so it uses the container app's managed identity.
Grant that identity access to the Foundry project (e.g. the **Azure AI User** role) and set its
non-secret settings on the app:

```bash
az containerapp update -g $RG -n $APP --set-env-vars \
  APP_ENV=demo FOUNDRY_PROJECT_ENDPOINT=<endpoint> FOUNDRY_MODEL_DEPLOYMENT=<deployment>
```

Decision records live in a SQLite file inside the container, so a restart or a new revision erases
them and replicas do not share them. Keep the app at one replica for the demo. The app has no
sign-in: anyone who can reach it can create records and spend model quota.

## GitHub OIDC identity

```bash
SP=$(az ad app create --display-name group8-github-deploy --query appId -o tsv)
az ad sp create --id $SP
az ad app federated-credential create --id $SP --parameters '{
  "name": "github-production",
  "issuer": "https://token.actions.githubusercontent.com",
  "subject": "repo:'$REPO':environment:production",
  "audiences": ["api://AzureADTokenExchange"]}'
RG_ID=$(az group show -n $RG --query id -o tsv)
az role assignment create --assignee $SP --role Contributor --scope $RG_ID
```

`Contributor` on the resource group only covers `az acr build` and `az containerapp update`.

## GitHub settings

In **Settings → Environments**, create `production`, add the team as required reviewers, and add
these **environment secrets**:

| Secret                  | Value                                     |
| ----------------------- | ----------------------------------------- |
| `AZURE_CLIENT_ID`       | `$SP`                                     |
| `AZURE_TENANT_ID`       | `az account show --query tenantId -o tsv` |
| `AZURE_SUBSCRIPTION_ID` | `az account show --query id -o tsv`       |

In **Settings → Secrets and variables → Actions → Variables**, add these **repository variables**
(repository level, because the job's skip check runs before it enters the environment):

| Variable               | Value  |
| ---------------------- | ------ |
| `ACR_NAME`             | `$ACR` |
| `AZURE_RESOURCE_GROUP` | `$RG`  |
| `CONTAINER_APP_NAME`   | `$APP` |

Then run **Actions → CD → Run workflow**, or push to `main`.
