# OpenShift Developer Sandbox

For a persistent public deployment, provision PostgreSQL first. Do not use container-local SQLite for production data.

1. Open the OpenShift Developer Sandbox console and select/create your project.
2. Install `oc` from the console's `?` menu → Command Line Tools; log in with the command shown in your console. Keep the token private.
3. Import this project from a Git repository using Developer → Add → Import from Git, or build/push the included Dockerfile using the Sandbox-supported workflow.
4. Provision PostgreSQL and obtain its connection URL privately.
5. Create environment secrets (replace values; never commit them):
   `oc create secret generic gaming-lounge-secrets --from-literal=SECRET_KEY='LONG_RANDOM_VALUE' --from-literal=OWNER_USERNAME='owner' --from-literal=OWNER_PASSWORD_HASH='WERKZEUG_HASH' --from-literal=DATABASE_URL='postgresql+psycopg://USER:PASSWORD@HOST:5432/DB'`
6. Configure the app deployment to consume those secret keys, set `COOKIE_SECURE=1`, and listen on port 8080. Configure readiness/liveness checks on `/` and resource requests/limits within your current Sandbox quota.
7. Create a Service on port 8080 and an HTTPS Route in the console.

Generate a password hash locally:
`python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('YOUR_LONG_PASSWORD'))"`

Sandbox quotas and catalog options can change. Use the current console deployment workflow. This project has no real payment gateway configured.
