FROM node:24.24.0-alpine AS build
WORKDIR /src
COPY package*.json .
RUN npm ci
COPY src src
COPY index.html tsconfig.json vite.config.js .
RUN npm run build
FROM nginx:stable-alpine
RUN apk upgrade --no-cache
COPY nginx.conf /etc/nginx/nginx.conf
COPY --from=build /src/dist /usr/share/nginx/html
USER 10001:10001
ENTRYPOINT ["nginx","-g","daemon off;"]
