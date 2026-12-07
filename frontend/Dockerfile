FROM node:24-alpine

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .

EXPOSE 4200

# proxy.conf.docker.json targets the Compose service name `backend`;
# proxy.conf.json (localhost) remains the default for local `npm start`.
CMD ["npx", "ng", "serve", "--host", "0.0.0.0", "--proxy-config", "proxy.conf.docker.json"]
