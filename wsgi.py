from serverless_wsgi import handle_request
# 这里替换成你的Flask入口文件！比如你的入口是app.py，就写from app import app
from app import app  

def handler(event, context):
    return handle_request(app, event, context)
