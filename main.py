'''
Starts a hello world webserver.
'''

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import sqlite3
import uvicorn
from fastapi.staticfiles import StaticFiles

app = FastAPI()
templates = Jinja2Templates(directory='templates')

def check_credentials(request: Request):
    '''
    returns username if user is logged in
    if not logged in, return None
    '''
    query_username = request.query_params.get('username')
    query_password = request.query_params.get('password')
    print('username=', query_username)
    print('password=', query_password)

    cookie_username = request.cookies.get('username')
    cookie_password = request.cookies.get('password')
    print('cookie_username=', cookie_username)
    print('cookie_password=', cookie_password)
    # FIXME

    username = cookie_username
    password = cookie_password

    if username == 'trump' and password == '12345':
        print(f'logged in as {username}')
        return 'trump'
    else:   
        print(f'not logged in')
        return None
# Internal Server Error:
# always means a python error inside of the function that corresponds to the route
# or "page" that you were conecting to in firefox

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get('/', response_class=HTMLResponse)
async def index(request: Request):
    message = None
    created_at = None
    username = None
    # extract username from database
    con = sqlite3.connect('twitter_clone.db')
    cur = con.cursor()
    sql = """
    SELECT messages.message, messages.created_at, users.username, users.age
    FROM messages JOIN users On messages.sender_id = users.id
    ORDER by messages.created_at DESC;
    """
    cur.execute(sql)
    messages = []
    for row in cur.fetchall():
        messages.append({
            "message": row[0],
            "created_at": row[1],
            "username": row[2],
            "age": row[3],
        })
    
    # create reponse
    return templates.TemplateResponse(
        request=request,
        name='index.html',
        context={
            'is_logged_in': check_credentials(request),
            'username': check_credentials(request),
            'messages': messages,
        }
    )

@app.get('/login', response_class=HTMLResponse)
async def login(request: Request):
    is_logged_in = False
    response = templates.TemplateResponse(
        request=request,
        name='login.html',
        context={
            'is_logged_in': check_credentials(request),
            'username': check_credentials(request),
        }
    )
    response.set_cookie(key='username', value=request.query_params.get('username'))
    response.set_cookie(key='password', value=request.query_params.get('password'))
    return response

@app.get('/logout', response_class=HTMLResponse)
async def logout(request: Request):
    response = templates.TemplateResponse(
        request=request,
        name='logout.html',
        context={
            'is_logged_in': check_credentials(request),
            'username': check_credentials(request),
        }
    )
    response.delete_cookie(key='username')
    response.delete_cookie(key='password')
    return response

@app.get('/create_user', response_class=HTMLResponse)
async def create_user(request: Request):
    return templates.TemplateResponse(
        request=request,
        name='create_user.html',
        context={
            'is_logged_in': check_credentials(request),
            'username': check_credentials(request),
        }
    )

@app.get('/create_message', response_class=HTMLResponse)
async def create_message(request: Request):
    return templates.TemplateResponse(
        request=request,
        name='create_message.html',
        context={
            'is_logged_in': check_credentials(request),
            'username': check_credentials(request),
        }
    )

if __name__ == '__main__':
    uvicorn.run("main:app", host='127.0.0.1', port=8080, reload=True)