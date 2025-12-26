FROM python:3.9

WORKDIR /app

COPY requirements.txt .

RUN pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt

COPY . .

EXPOSE 80

ENV PRODUCT 1

CMD ["./start.sh"]