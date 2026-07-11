FROM node:20-alpine

WORKDIR /app
COPY package.json yarn.lock* ./
RUN yarn install --frozen-lockfile
COPY . .

ENV REACT_APP_BACKEND_URL=http://localhost:8001
ENV WDS_SOCKET_PORT=3000
EXPOSE 3000
CMD ["yarn", "start"]