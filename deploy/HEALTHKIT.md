# Optional deployment to health.zwgandr.cn

The course project runs locally and does not require this server. The current
PHP step-upload API can remain separate; the Streamlit app reads files directly.

1. Put the clean project at `/www/wwwroot/healthkit`.
2. Use Python 3.11+ and run the README's Linux environment/install/test commands.
3. Run Streamlit on 127.0.0.1:8501. The supplied systemd service is a template;
   verify the service account and paths before installing it.
4. Back up the existing Nginx site configuration. Add the supplied proxy location
   to the existing TLS site, preserving more-specific existing /api/ locations.
5. Check `nginx -t` before reloading Nginx. Keep port 8501 private.
6. Verify the site in a browser, all three pages, and the sample-data download.

Do not store personal uploads in the public source tree. Session uploads are
processed on the server, so use a server you trust and sufficient memory. The
app has no user account or persistent health-data storage. HTTPS remains handled
by the existing reverse proxy. Domain publishing is separate from local tests.
