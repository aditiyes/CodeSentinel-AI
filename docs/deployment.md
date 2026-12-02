# Deploying CodeSentinel AI on Render

The project is configured as a Render Blueprint. The service is stateless: it keeps no user accounts, uploaded code, or analysis history.

1. Push the repository to GitHub.
2. Sign in to Render and choose **New → Blueprint**.
3. Connect the `CodeSentinel-AI` GitHub repository and approve repository access when prompted.
4. Review the `codesentinel-ai` web service and select **Apply**.
5. Wait for the build to finish, then open the Render service URL.
6. Confirm the landing page loads and `/healthz` responds with `{"status":"ok"}`.

The blueprint sets Python 3.11.11, installs `requirements.txt`, runs Uvicorn on Render's `$PORT`, and checks `/healthz`. No secret environment variables or database are needed for this demo.

Free Render services may sleep while idle. A successful GitHub push or completed build is not proof of a live deployment; verify the URL and health endpoint after Render finishes.
