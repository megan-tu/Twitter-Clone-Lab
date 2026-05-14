'''
Starts a hello world webserver.
'''

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import sqlite3
import uvicorn
from fastapi.staticfiles import StaticFiles
import re
from datetime import datetime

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

    username = cookie_username
    password = cookie_password

    con = sqlite3.connect('twitter_clone.db')
    cur = con.cursor()
    sql = """
    SELECT username FROM users WHERE username = ? and password = ?;
    """
    cur.execute(sql, (username, password))
    row = cur.fetchone()
    con.close()
    if row is not None:
        return username
    else:
        return None

def linkify(text):
    """
    Convert URLs in text into clickable HTML links.
    """
    url_pattern = r'(https?://[^\s]+)'
    return re.sub(
        url_pattern,
        r'<a href="\1" target="_blank">\1</a>',
        text
    )

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get('/', response_class=HTMLResponse)
async def index(request: Request):
    page = request.query_params.get("page", "0")
    page = int(page)
    limit = 50
    offset = page * limit
    message = None
    created_at = None
    username = None
    with sqlite3.connect('twitter_clone.db') as con:
        cur = con.cursor()
        sql = """
        SELECT messages.id, messages.message, messages.created_at, messages.edited_at, messages.is_edited, users.username, users.age
        FROM messages JOIN users On messages.sender_id = users.id
        ORDER by messages.created_at DESC
        LIMIT ? OFFSET ?;
        """
        cur.execute(sql, (limit, offset))
        rows = cur.fetchall()
    messages = []
    for row in rows:
        messages.append({
            "id": row[0],
            "message": linkify(row[1]),
            "created_at": row[2],
            "edited_at": row[3],
            "is_edited": row[4],
            "username": row[5],
            "age": row[6],
        })
    
    # create reponse
    return templates.TemplateResponse(
        request=request,
        name='index.html',
        context={
            'is_logged_in': check_credentials(request),
            'username': check_credentials(request),
            'messages': messages,
            'page': page,
        }
    )

@app.get('/login', response_class=HTMLResponse)
async def login(request: Request):
    username = request.query_params.get('username')
    password = request.query_params.get('password')
    if username is not None and password is not None:
        if username is not None and password is not None:
            con = sqlite3.connect('twitter_clone.db')
            cur = con.cursor()
            sql = """
            SELECT username FROM users WHERE username = ? AND password = ?;
            """
            cur.execute(sql, (username, password))
            row = cur.fetchone()
            con.close()
            if row is not None:
                response = RedirectResponse(url='/', status_code=302)
                response.set_cookie(key='username', value=request.query_params.get('username'))
                response.set_cookie(key='password', value=request.query_params.get('password'))
                return response
        
            return templates.TemplateResponse(
                request=request,
                name='login.html',
                context={
                    'is_logged_in': False,
                    'username': None,
                    'error': 'Invalid username or password',
                }
            )

    return templates.TemplateResponse(
        request=request,
        name='login.html',
        context={
            'is_logged_in': False,
            'username': None,
            'error': None,
        }
    )


@app.get('/logout', response_class=HTMLResponse)
async def logout(request: Request):
    response = RedirectResponse(url='/', status_code=302)
    response.delete_cookie(key='username')
    response.delete_cookie(key='password')
    return response

@app.get('/create_user', response_class=HTMLResponse)
async def create_user(request: Request):
    username = request.query_params.get('username')
    password = request.query_params.get('password')
    password2 = request.query_params.get('password2')
    age = request.query_params.get('age')
    error = None
    if username and password and password2 and age:
        if password != password2:
            error = 'Passwords do not match'
        else:
            try:
                con = sqlite3.connect('twitter_clone.db')
                cur = con.cursor()
                sql = """
                INSERT INTO users (username, password, age)
                VALUES (?, ?, ?);
                """
                cur.execute(sql,(username, password, age))
                con.commit()
                con.close()
                response = RedirectResponse(url='/', status_code=302)
                response.set_cookie(key='username', value=username)
                response.set_cookie(key='password', value=password)
                return response
            except sqlite3.IntegrityError:
                error = 'That username already exists'

    return templates.TemplateResponse(
        request=request,
        name='create_user.html',
        context={
            'is_logged_in': check_credentials(request),
            'username': check_credentials(request),
            'error': error,
        }
    )

@app.get('/create_message', response_class=HTMLResponse)
async def create_message(request: Request):
    username = check_credentials(request)
    if username is None:
        return RedirectResponse(url='/login', status_code=302)
    message = request.query_params.get('message')
    error = None
    if message:
        with sqlite3.connect('twitter_clone.db', timeout=10) as con:
            cur = con.cursor()
            sql = """
            SELECT id FROM users WHERE username = ?;
            """
            cur.execute(sql, (username,))
            row = cur.fetchone()
            sender_id = row[0]
            sql = """
            INSERT INTO messages (sender_id, message) VALUES (?, ?);
            """
            cur.execute(sql, (sender_id, message))
        return RedirectResponse(url='/', status_code=302)
    return templates.TemplateResponse(
        request=request,
        name='create_message.html',
        context={
            'is_logged_in': True,
            'username': username,
            'error': error,
        }
    )

@app.get('/delete_message/{message_id}',response_class=HTMLResponse)
async def delete_message(request: Request, message_id: int):

    username = check_credentials(request)
    if username is None:
        return RedirectResponse(url='/login', status_code=302)
    with sqlite3.connect('twitter_clone.db') as con:
        cur = con.cursor()

        sql = """
        SELECT messages.id FROM messages
        JOIN users ON messages.sender_id = users.id
        WHERE messages.id = ? AND users.username = ?;
        """

        cur.execute(sql, (message_id, username))
        row = cur.fetchone()
        if row is not None:
            sql = """
            DELETE FROM messages WHERE id = ?;
            """
            cur.execute(sql, (message_id,))

    return RedirectResponse(url='/', status_code=302)

@app.get('/edit_message/{message_id}', response_class=HTMLResponse)
async def edit_message(request: Request, message_id: int):

    username = check_credentials(request)
    if username is None:
        return RedirectResponse(url='/login', status_code=302)
    with sqlite3.connect('twitter_clone.db', timeout=10) as con:
        cur = con.cursor()

        sql = """
        SELECT messages.message FROM messages
        JOIN users ON messages.sender_id = users.id
        WHERE messages.id = ? AND users.username = ?;
        """

        cur.execute(sql, (message_id, username))
        row = cur.fetchone()
        if row is None:
            return RedirectResponse(url='/', status_code=302)
        current_message = row[0]
        new_message = request.query_params.get('message')
        if new_message is not None and new_message.strip() != "":
            sql = """
            UPDATE messages
            SET message = ?,
                edited_at = ?,
                is_edited = 1
            WHERE id = ?;
            """
            cur.execute(sql, (new_message, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), message_id))
            return RedirectResponse(url='/', status_code=302)
    return templates.TemplateResponse(
        request=request,
        name='edit_message.html',
        context={
            'is_logged_in': True,
            'username': username,
            'message_id': message_id,
            'current_message': current_message,
            'error': None,
        }
    )

@app.post('/delete_account')
async def delete_account(request: Request):
    username = check_credentials(request)
    if username is None:
        return RedirectResponse(url='/login', status_code=302)
    with sqlite3.connect('twitter_clone.db', timeout=10) as con:
        cur = con.cursor()
        sql = """
        SELECT id FROM users
        WHERE username = ?;
        """

        cur.execute(sql, (username,))
        row = cur.fetchone()
        if row is not None:
            user_id = row[0]
            sql = """
            DELETE FROM messages
            WHERE sender_id = ?;
            """

            cur.execute(sql, (user_id,))
            sql = """
            DELETE FROM users
            WHERE id = ?;
            """

            cur.execute(sql, (user_id,))
            con.commit()
    response = RedirectResponse(url='/', status_code=302)
    response.delete_cookie(key='username')
    response.delete_cookie(key='password')
    return response

if __name__ == '__main__':
    uvicorn.run("main:app", host='127.0.0.1', port=8080, reload=True)