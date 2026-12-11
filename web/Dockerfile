# The image of the website: nginx serving the pages of frontend/
# and forwarding everything under /api/ to the API.
FROM nginx:1.29-alpine

# Only the files of the pages: everything in this folder is public.
COPY frontend/*.html frontend/*.js frontend/*.css /usr/share/nginx/html/

# At start, nginx fills in ${API_ADDRESS} and writes /etc/nginx/conf.d/default.conf.
COPY web/default.conf.template /etc/nginx/templates/default.conf.template