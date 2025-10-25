FROM node:20-alpine AS builder
WORKDIR /app

COPY package*.json ./
RUN npm ci --silent

COPY . .
ENV CI=false
RUN npm run build

FROM node:20-alpine
WORKDIR /app

RUN npm i -g serve

COPY --from=builder /app/build /app/build

ENV PORT=3000
EXPOSE 3000

CMD ["serve", "-s", "build", "-l", "3000"]
