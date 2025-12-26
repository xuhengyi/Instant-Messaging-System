FROM node:18 AS builder

ENV NEXT_PUBLIC_PRODUCT 1

WORKDIR /build

COPY package.json yarn.lock ./

RUN yarn config set registry https://registry.npmmirror.com && yarn

COPY . .

RUN yarn build

FROM node:18 AS runner

WORKDIR /app

COPY --from=builder /build/.next/standalone .

COPY --from=builder /build/.next/static .next/static

COPY --from=builder /build/public public

ENV PORT 80

ENV NEXT_PUBLIC_PRODUCT 1

EXPOSE 80

CMD ["node", "server.js"]