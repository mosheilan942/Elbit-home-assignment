FROM nginx:1.30.8

# At startup the image fills in ${...} in the templates using environment variables.
# The filter limits that to APP_ names, so an environment variable can never
# overwrite an Nginx variable such as $remote_addr.
ENV NGINX_ENVSUBST_FILTER=^APP_

# Where the app is. Override at run time with -e APP_UPSTREAM=<name>:<port>.
ENV APP_UPSTREAM=app:5000

# Rendered to /etc/nginx/conf.d/default.conf, which replaces the default site.
COPY templates/default.conf.template /etc/nginx/templates/default.conf.template
