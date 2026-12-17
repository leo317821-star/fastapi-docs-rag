# Judge spot-check

Result: the reviewer agreed with the judge on all 15 items (2026-12-17).

For each item: do you agree with the judge on **key facts** (present / missing) and on **unsupported claims**? Passages are what the RAG saw.

## 1. q014 · how-to
**Q:** My signup endpoint returns the created user, but the plaintext password shows up in the response. How do I keep it out?

**Expected:** Use a separate output model without the password (e.g. UserOut) as response_model, or annotate the return type with a base model that lacks the password; FastAPI filters the response to the declared fields.

**Answer:**

Use a separate output model without the password field, and declare it with `response_model`. Your endpoint should not return the input model directly.

```python
class UserIn(BaseModel):
    username: str
    password: str
    email: EmailStr
    full_name: str | None = None

class UserOut(BaseModel):
    username: str
    email: EmailStr
    full_name: str | None = None

@app.post("/user/", response_model=UserOut)
async def create_user(user: UserIn) -> Any:
    return user
```

With `response_model=UserOut`, FastAPI filters the returned data so the password is not sent to the client [1]. The docs also warn against the alternative: returning the same model that contains the password can expose it to every client, and you should never send a plain password in a response unless you know the caveats [1].

**Judge — key facts:**
- ✅ declare an output model without the password — *The answer tells the user to use a separate output model without the password field and declare it with response_model, which matches the fact.*
- ✅ FastAPI filters out fields not in the response model — *The answer says that with response_model=UserOut, FastAPI filters the returned data so the password is not sent. This paraphrases the filtering of fields not in the response model, though it is a specific instance rather than the general rule.*

**Judge — unsupported claims:** ['Your endpoint should not return the input model directly.']

<details><summary>Passages</summary>

**[1] tutorial/response-model**

````
= None

# Don't do this in production!
@app.post("/user/")
async def create_user(user: UserIn) -> UserIn:
    return user
```

Now, whenever a browser is creating a user with a password, the API will return the same password in the response.

In this case, it might not be a problem, because it's the same user sending the password.

But if we use the same model for another *path operation*, we could be sending our user's passwords to every client.

**Danger:**

Never store the plain password of a user or send it in a response like this, unless you know all the caveats and you know what you are doing.

## Add an output model

We can instead create an input model with the plaintext password and an output model without it:

```python
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, EmailStr

app = FastAPI()

class UserIn(BaseModel):
    username: str
    password: str
    email: EmailStr
    full_name: str | None = None

class UserOut(BaseModel):
    username: str
    email: EmailStr
    full_name: str | None = None

@app.post("/user/", response_model=UserOut)
async def create_user(user: UserIn) -> Any:
    return user
```

Here, even though our *path operation function* is returning the same input user that contains the password:

```python
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, EmailStr

app = FastAPI()

class UserIn(BaseModel):
    username
````

**[2] tutorial/security/simple-oauth2**

````
,
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

@app.post("/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDB(**user_dict)
    hashed_password = fake_hash_password(form_data.password)
    if not hashed_password == user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    return {"access_token": user.username, "token_type": "bearer"}

@app.get("/users/me")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return current_user
```

### Check the password

At this point we have the user data from our database, but we haven't checked the password.

Let's put that data in the Pydantic `UserInDB` model first.

You should never save plaintext passwords, so, we'll use the (fake) password hashing system
````

**[3] tutorial/security/simple-oauth2**

````
Exception(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

@app.post("/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDB(**user_dict)
    hashed_password = fake_hash_password(form_data.password)
    if not hashed_password == user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    return {"access_token": user.username, "token_type": "bearer"}

@app.get("/users/me")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return current_user
```

`OAuth2PasswordRequestForm` is a class dependency that declares a form body with:

* The `username`.
* The `password`.
* An optional `scope` field as a big string, composed 
````

**[4] tutorial/security/simple-oauth2**

````
app.post("/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDB(**user_dict)
    hashed_password = fake_hash_password(form_data.password)
    if not hashed_password == user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    return {"access_token": user.username, "token_type": "bearer"}

@app.get("/users/me")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return current_user
```

**Note:**

The additional header `WWW-Authenticate` with value `Bearer` we are returning here is also part of the spec.

Any HTTP (error) status code 401 "UNAUTHORIZED" is supposed to also return a `WWW-Authenticate` header.

In the case of bearer tokens (our case), the value of that header should be `Bearer`.

You can actually skip that extra header and it would still work.

But it's provided here to be compliant with the specifications.

Also, there might be tools that expect and use it (now or in the future) and that might be useful for you or your users, now or in the future.

That's the benefit of standards...

## See it 
````

**[5] tutorial/security/simple-oauth2**

````
questForm, Depends()]):
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDB(**user_dict)
    hashed_password = fake_hash_password(form_data.password)
    if not hashed_password == user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    return {"access_token": user.username, "token_type": "bearer"}

@app.get("/users/me")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return current_user
```

**Tip:**

By the spec, you should return a JSON with an `access_token` and a `token_type`, the same as in this example.

This is something that you have to do yourself in your code, and make sure you use those JSON keys.

It's almost the only thing that you have to remember to do correctly yourself, to be compliant with the specifications.

For the rest, **FastAPI** handles it for you.

## Update the dependencies

Now we are going to update our dependencies.

We want to get the `current_user` *only* if this user is active.

So, we create an additional dependency `get_current_active_user` that in turn uses `get_current_user` as a dependency.

Both of these dependencies will just return an HTTP error if the user doesn't exist
````

</details>

## 2. q054 · how-to
**Q:** How can I make every endpoint of an app return HTML unless told otherwise, instead of JSON?

**Expected:** Set default_response_class=HTMLResponse when creating the FastAPI app (or an APIRouter).

**Answer:**

The context doesn't show a way to make every endpoint return HTML by default. It only shows how to set the response class on individual path operations. You can set `response_class` in the path operation decorator, and FastAPI will document that response type as HTML [1][2]:

```python
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI()

@app.get("/items/", response_class=HTMLResponse)
async def read_items():
    html_content = "<html><body><h1>Look ma! HTML!</h1></body></html>"
    return HTMLResponse(content=html_content, status_code=200)
```

Returning a `Response` directly overrides the default JSON behavior, and declaring `response_class` tells FastAPI how to document it [1][2]. The context doesn't describe an app-wide default, so you would need to add `response_class=HTMLResponse` to each endpoint.

**Judge — key facts:**
- ❌ use default_response_class — *The answer never mentions default_response_class; it only discusses setting response_class on individual path operations.*
- ❌ it can be set on FastAPI or APIRouter — *The answer never says the default response class can be set on FastAPI or APIRouter; it only mentions per-endpoint response_class.*

**Judge — unsupported claims:** ['You would need to add response_class=HTMLResponse to each endpoint to get HTML responses, since no app-wide default exists.']

<details><summary>Passages</summary>

**[1] advanced/custom-response**

````
# Custom Response - HTML, Stream, File, others

By default, **FastAPI** will return JSON responses.

You can override it by returning a `Response` directly as seen in [Return a Response directly](response-directly.md).

But if you return a `Response` directly (or any subclass, like `JSONResponse`), the data won't be automatically converted (even if you declare a `response_model`), and the documentation won't be automatically generated (for example, including the specific "media type", in the HTTP header `Content-Type` as part of the generated OpenAPI).

But you can also declare the `Response` that you want to be used (e.g. any `Response` subclass), in the *path operation decorator* using the `response_class` parameter.

The contents that you return from your *path operation function* will be put inside of that `Response`.

**Note:**

If you use a response class with no media type, FastAPI will expect your response to have no content, so it will not document the response format in its generated OpenAPI docs.

## JSON Responses

By default FastAPI returns JSON responses.

If you declare a [Response Model](../tutorial/response-model.md) FastAPI will use it to serialize the data to JSON, using Pydantic.

If you don't declare a response model, FastAPI will use the `jsonable_encoder` explained in [JSON Compatible Encoder](../tutorial/encoder.md) and put it in a `JSONResponse`.

If you declare a `response_class` with a 
````

**[2] advanced/custom-response**

````
content = """
    <html>
        <head>
            <title>Some HTML in here</title>
        </head>
        <body>
            <h1>Look ma! HTML!</h1>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content, status_code=200)

@app.get("/items/", response_class=HTMLResponse)
async def read_items():
    return generate_html_response()
```

In this example, the function `generate_html_response()` already generates and returns a `Response` instead of returning the HTML in a `str`.

By returning the result of calling `generate_html_response()`, you are already returning a `Response` that will override the default **FastAPI** behavior.

But as you passed the `HTMLResponse` in the `response_class` too, **FastAPI** will know how to document it in OpenAPI and the interactive docs as HTML with `text/html`:

## Available responses

Here are some of the available responses.

Keep in mind that you can use `Response` to return anything else, or even create a custom sub-class.

**Note: Technical Details**

You could also use `from starlette.responses import HTMLResponse`.

**FastAPI** provides the same `starlette.responses` as `fastapi.responses` just as a convenience for you, the developer. But most of the available responses come directly from Starlette.

### `Response`

The main `Response` class, all the other responses inherit from it.

You can return it directly.

It accepts the following parameters:

* `content` - A 
````

**[3] advanced/custom-response**

````
your *path operation* function.

## Custom response class

You can create your own custom response class, inheriting from `Response` and using it.

For example, let's say that you want to use [`orjson`](https://github.com/ijl/orjson) with some settings.

Let's say you want it to return indented and formatted JSON, so you want to use the orjson option `orjson.OPT_INDENT_2`.

You could create a `CustomORJSONResponse`. The main thing you have to do is create a `Response.render(content)` method that returns the content as `bytes`:

```python
from typing import Any

import orjson
from fastapi import FastAPI, Response

app = FastAPI()

class CustomORJSONResponse(Response):
    media_type = "application/json"

    def render(self, content: Any) -> bytes:
        assert orjson is not None, "orjson must be installed"
        return orjson.dumps(content, option=orjson.OPT_INDENT_2)

@app.get("/", response_class=CustomORJSONResponse)
async def main():
    return {"message": "Hello World"}
```

Now instead of returning:

```json
{"message": "Hello World"}
```

...this response will return:

```json
{
  "message": "Hello World"
}
```

Of course, you will probably find much better ways to take advantage of this than formatting JSON. 😉

### `orjson` or Response Model

If 
````

**[4] advanced/templates**

````
('static', path='/styles.css') }}" rel="stylesheet">
</head>
<body>
    <h1><a href="{{ url_for('read_item', id=id) }}">Item ID: {{ id }}</a></h1>
</body>
</html>
```

### Template Context Values

In the HTML that contains:

```jinja
Item ID: {{ id }}
```

...it will show the `id` taken from the "context" `dict` you passed:

```Python
{"id": id}
```

For example, with an ID of `42`, this would render:

```html
Item ID: 42
```

### Template `url_for` Arguments

You can also use `url_for()` inside of the template, it takes as arguments the same arguments that would be used by your *path operation function*.

So, the section with:

```jinja
<a href="{{ url_for('read_item', id=id) }}">
```

...will generate a link to the same URL that would be handled by the *path operation function* `read_item(id=id)`.

`url_for()` returns an absolute URL, including the scheme and host, based on the current request.

For example, if your application is served at `https://example.com`, with an ID of `42`, this would render:

```html
<a href="https://example.com/items/42
````

**[5] advanced/additional-responses**

````
",
                        "type": "string"
                    }
                }
            },
            "Item": {
                "title": "Item",
                "required": [
                    "id",
                    "value"
                ],
                "type": "object",
                "properties": {
                    "id": {
                        "title": "Id",
                        "type": "string"
                    },
                    "value": {
                        "title": "Value",
                        "type": "string"
                    }
                }
            },
            "ValidationError": {
                "title": "ValidationError",
                "required": [
                    "loc",
                    "msg",
                    "type"
                ],
                "type": "object",
                "properties": {
                    "loc": {
                        "title": "Location",
                        "type": "array",
                        "items": {
                            "type": "string"
                        }
                    },
                    "msg": {
                        "title": "Message",
                        "type": "string"
                    },
                    "type": {
                        "title": "Error Type",
                        "type": "string"
                    }
                }
            },
            "HTTPValidationError": {
                "title": "HTTPValidationError",
                "type": "object",
                "properties": {
                    "detail": {
                        "title": "Detail",
                        "type": "array",
                        "items": {
                            "$ref": "#/components/schemas/ValidationError"
                        }
                    }
                }
            }
        }
    }
}
```

## Additional media types for the main response

You can use this same `responses` parameter to add different media types for the same main response.

For example, you can add an additional media type of `image/png`, declaring that your *path operation* can return a JSON object 
````

</details>

## 3. q060 · factual
**Q:** Can a WebSocket endpoint use Depends, Query and Header like normal routes, and should it raise HTTPException on bad input?

**Expected:** Yes, Depends, Security, Cookie, Header, Path and Query work the same way. But raising HTTPException makes no sense there; raise a WebSocketException with a valid closing code instead.

**Answer:**

Yes. In WebSocket endpoints you can import and use `Depends`, `Security`, `Cookie`, `Header`, `Path`, and `Query`, and they work the same way as in other FastAPI path operations [1][4].

No, it shouldn't raise `HTTPException`. Because it's a WebSocket, raising `HTTPException` doesn't make sense, so you raise `WebSocketException` instead. You should use a closing code from the valid codes defined in the RFC 6455 specification [2].

```python
async def get_cookie_or_token(
    session: Annotated[str | None, Cookie()] = None,
    token: Annotated[str | None, Query()] = None,
):
    if session is None and token is None:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION)
    return session or token
```

[2]

**Judge — key facts:**
- ✅ Depends, Query, Header, etc. work in WebSocket endpoints — *The answer states that Depends, Security, Cookie, Header, Path, and Query can be used in WebSocket endpoints the same way as in other path operations.*
- ✅ raise WebSocketException instead of HTTPException — *The answer explicitly says not to raise HTTPException and to raise WebSocketException instead.*

**Judge — unsupported claims:** ["The get_cookie_or_token signature in the answer's code, which declares session as Cookie() and token as Query() with str | None defaults of None, is not shown in the passages, which cut off the function header."]

<details><summary>Passages</summary>

**[1] advanced/websockets**

````
`Cookie`
* `Header`
* `Path`
* `Query`

They work the same way as for other FastAPI endpoints/*path operations*:

```python
from typing import Annotated

from fastapi import (
    Cookie,
    Depends,
    FastAPI,
    Query,
    WebSocket,
    WebSocketException,
    status,
)
from fastapi.responses import HTMLResponse

app = FastAPI()

html = """
<!DOCTYPE html>
<html>
    <head>
        <title>Chat</title>
    </head>
    <body>
        <h1>WebSocket Chat</h1>
        <form action="" onsubmit="sendMessage(event)">
            <label>Item ID: <input type="text" id="itemId" autocomplete="off" value="foo"/></label>
            <label>Token: <input type="text" id="token" autocomplete="off" value="some-key-token"/></label>
            <button onclick="connect(event)">Connect</button>
            <hr>
            <label>Message: <input type="text" id="messageText" autocomplete="off"/></label>
            <button>Send</button>
        </form>
        <ul id='messages'>
        </ul>
        <script>
        var ws = null;
            function connect(event) {
                var itemId = document.getElementById("itemId")
                var token = document.getElementById("token")
                ws = new WebSocket("ws://localhost:8000/
````

**[2] advanced/websockets**

````
is None and token is None:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION)
    return session or token

@app.websocket("/items/{item_id}/ws")
async def websocket_endpoint(
    *,
    websocket: WebSocket,
    item_id: str,
    q: int | None = None,
    cookie_or_token: Annotated[str, Depends(get_cookie_or_token)],
):
    await websocket.accept()
    while True:
        data = await websocket.receive_text()
        await websocket.send_text(
            f"Session cookie or query token value is: {cookie_or_token}"
        )
        if q is not None:
            await websocket.send_text(f"Query parameter q is: {q}")
        await websocket.send_text(f"Message text was: {data}, for item ID: {item_id}")
```

**Note:**

As this is a WebSocket it doesn't really make sense to raise an `HTTPException`, instead we raise a `WebSocketException`.

You can use a closing code from the [valid codes defined in the specification](https://tools.ietf.org/html/rfc6455#section-7.4.1).

### Try the WebSockets with dependencies

Run your application:

```console
$ uv run fastapi dev

INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

Open 
````

**[3] how-to/custom-request-and-route**

````
> Response:
            try:
                return await original_route_handler(request)
            except RequestValidationError as exc:
                body = await request.body()
                detail = {"errors": exc.errors(), "body": body.decode()}
                raise HTTPException(status_code=422, detail=detail)

        return custom_route_handler

app = FastAPI()
app.router.route_class = ValidationErrorLoggingRoute

@app.post("/")
async def sum_numbers(numbers: Annotated[list[int], Body()]):
    return sum(numbers)
```

If an exception occurs, the `Request` instance will still be in scope, so we can read and make use of the request body when handling the error:

```python
from collections.abc import Callable
from typing import Annotated

from fastapi import Body, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute

class ValidationErrorLoggingRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            try:
                return await original_route_handler(request)
            except RequestValidationError as exc:
                body = await request.body()
                detail = {"errors": exc.errors(), "body": body.decode()}
                raise HTTPException(status_code=422, detail=detail)

        return custom_route_handler

app = FastAPI()
app.
````

**[4] advanced/websockets**

````
)
async def get():
    return HTMLResponse(html)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    while True:
        data = await websocket.receive_text()
        await websocket.send_text(f"Message text was: {data}")
```

You can receive and send binary, text, and JSON data.

## Try it

Put your code in a file `main.py` and then run your application:

```console
$ uv run fastapi dev

INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

Open your browser at [http://127.0.0.1:8000](http://127.0.0.1:8000).

You will see a simple page like:

You can type messages in the input box, and send them:

And your **FastAPI** application with WebSockets will respond back:

You can send (and receive) many messages:

And all of them will use the same WebSocket connection.

## Using `Depends` and others

In WebSocket endpoints you can import from `fastapi` and use:

* `Depends`
* `Security`
* `Cookie`
* `Header`
* `Path`
* `Query`

They work the same way as for other FastAPI endpoints/*path operations*:

```python
from typing import Annotated

from fastapi import (
    Cookie,
    Depends,
    FastAPI,
    Query,
    WebSocket
````

**[5] how-to/custom-request-and-route**

````
data (if necessary) before passing it to our *path operations*.

After that, all of the processing logic is the same.

But because of our changes in `GzipRequest.body`, the request body will be automatically decompressed when it is loaded by **FastAPI** when needed.

## Accessing the request body in an exception handler

**Tip:**

To solve this same problem, it's probably a lot easier to use the `body` in a custom handler for `RequestValidationError` ([Handling Errors](../tutorial/handling-errors.md#use-the-requestvalidationerror-body)).

But this example is still valid and it shows how to interact with the internal components.

We can also use this same approach to access the request body in an exception handler.

All we need to do is handle the request inside a `try`/`except` block:

```python
from collections.abc import Callable
from typing import Annotated

from fastapi import Body, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute

class ValidationErrorLoggingRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            try:
                return await original_route_handler(request)
            except RequestValidationError as exc:
                body = await request.body()
                detail = {"errors": exc.errors(), "body": body.decode()}
                raise HTTPException(
````

</details>

## 4. q075 · vague
**Q:** i need to send a huge generated csv to the client bit by bit instead of building it all in memory first

**Expected:** Use StreamingResponse with a generator (sync or async) that yields the chunks; the body is streamed as it is produced.

**Answer:**

The context supports streaming with a generator that `yield`s chunks, but it doesn't include a complete CSV example or the response class to use for a plain file download.

The stream data guide uses a generator function that yields chunks from a file-like object, and it closes the file with a `with` block after the generator finishes [1]. You can apply the same pattern to rows you generate, so each chunk is produced and sent without building the whole file in memory:

```python
import csv
import io

def generate_rows():
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    for i in range(1_000_000):
        writer.writerow([i, f"name-{i}"])
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate()
```

This is an illustration built on the yield pattern from [1], not code from the context. The context doesn't show how to hand this generator to a response.

If the row generation does blocking I/O, the guide notes that a regular `def` path operation runs on a threadpool worker, which avoids blocking the event loop [1].

Server-Sent Events are a different mechanism for event streams. `ServerSentEvent` and `raw_data` send SSE-framed messages, which isn't a raw CSV download [2][4]. I don't have enough context to say how to return a streamed CSV file to the client, so I don't know the exact response setup from the provided docs.

**Judge — key facts:**
- ❌ use StreamingResponse — *The answer never mentions StreamingResponse; it says the response class to use is not shown in the context.*
- ❌ pass a generator or async generator that yields chunks — *The answer shows a generator that yields chunks but explicitly says the context does not show how to hand this generator to a response, so passing it to a response is not stated.*

**Judge — unsupported claims:** ['You can apply the same pattern to rows you generate, so each chunk is produced and sent without building the whole file in memory.', 'The generate_rows example using csv.writer, io.StringIO, buffer.seek(0) and buffer.truncate() to yield CSV chunks is code that no passage shows.']

<details><summary>Passages</summary>

**[1] advanced/stream-data**

````
image() as image_file:
        for chunk in image_file:
            yield chunk
```

**Note: Technical Details**

The other two variables, `image_base64` and `binary_image`, are an image encoded in Base64, and then converted to bytes, to then pass it to `io.BytesIO`.

Only so that it can live in the same file for this example and you can copy it and run it as is. 🥚

By using a `with` block, we make sure that the file-like object is closed after the generator function (the function with `yield`) is done. So, after it finishes sending the response.

It wouldn't be that important in this specific example because it's a fake in-memory file (with `io.BytesIO`), but with a real file, it would be important to make sure the file is closed after the work with it is done.

### Files and Async

In most cases, file-like objects are not compatible with async and await by default.

For example, they don't have an `await file.read()`, or `async for chunk in file`.

And in many cases, reading them would be a blocking operation (that could block the event loop), because they are read from disk or from the network.

**Note:**

The example above is actually an exception, because the `io.BytesIO` object is already in memory, so reading it won't block anything.

But in many cases reading a file or a file-like object would block.

To avoid blocking the event loop, you can simply declare the *path operation function* with regular `def` instead of `async def`, that way FastAPI will run it on a threadpool worker, to 
````

**[2] tutorial/server-sent-events**

````
()

@app.get("/logs/stream", response_class=EventSourceResponse)
async def stream_logs() -> AsyncIterable[ServerSentEvent]:
    logs = [
        "2025-01-01 INFO  Application started",
        "2025-01-01 DEBUG Connected to database",
        "2025-01-01 WARN  High memory usage detected",
    ]
    for log_line in logs:
        yield ServerSentEvent(raw_data=log_line)
```

**Note:**

`data` and `raw_data` are mutually exclusive. You can only set one of them on each `ServerSentEvent`.

## Resuming with `Last-Event-ID`

When a browser reconnects after a connection drop, it sends the last received `id` in the `Last-Event-ID` header.

You can read it as a header parameter and use it to resume the stream from where the client left off:

```python
from collections.abc import AsyncIterable
from typing import Annotated

from fastapi import FastAPI, Header
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    price: float

items = [
    Item(name="Plumbus", price=32.99),
    Item(name="Portal Gun", price=999.99),
    Item(name="Meeseeks Box", price=49.99),
]

@app.get("/items/stream", response_class=EventSourceResponse)
async def stream_items(
    last_event_id: Annota
````

**[3] tutorial/server-sent-events**

````
in this case the function is not async, the right return type would be `Iterable[Item]`:

```python
@app.get("/items/stream-no-async", response_class=EventSourceResponse)
def sse_items_no_async() -> Iterable[Item]:
    for item in items:
        yield item
```

### No Return Type

You can also omit the return type. FastAPI will use the [`jsonable_encoder`](./encoder.md) to convert the data and send it.

```python
@app.get("/items/stream-no-annotation", response_class=EventSourceResponse)
async def sse_items_no_annotation():
    for item in items:
        yield item
```

## `ServerSentEvent`

If you need to set SSE fields like `event`, `id`, `retry`, or `comment`, you can yield `ServerSentEvent` objects instead of plain data.

Import `ServerSentEvent` from `fastapi.sse`:

```python
from collections.abc import AsyncIterable

from fastapi import FastAPI
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    price: float

items = [
    Item(name="Plumbus", price=32.99),
    Item(name="Portal Gun", price=999.99),
    Item(name="Meeseeks Box", price=49
````

**[4] tutorial/server-sent-events**

````
Item(BaseModel):
    name: str
    price: float

items = [
    Item(name="Plumbus", price=32.99),
    Item(name="Portal Gun", price=999.99),
    Item(name="Meeseeks Box", price=49.99),
]

@app.get("/items/stream", response_class=EventSourceResponse)
async def stream_items() -> AsyncIterable[ServerSentEvent]:
    yield ServerSentEvent(comment="stream of item updates")
    for i, item in enumerate(items):
        yield ServerSentEvent(data=item, event="item_update", id=str(i + 1), retry=5000)
```

The `data` field is always encoded as JSON. You can pass any value that can be serialized as JSON, including Pydantic models.

## Raw Data

If you need to send data **without** JSON encoding, use `raw_data` instead of `data`.

This is useful for sending pre-formatted text, log lines, or special "sentinel" (A value used to indicate a special condition or state) values like `[DONE]`.

```python
from collections.abc import AsyncIterable

from fastapi import FastAPI
from fastapi.sse import EventSourceResponse, ServerSentEvent

app = FastAPI()

@app.get("/logs/stream", response_class=EventSourceResponse)
async def stream_logs() -> AsyncIterable[ServerSentEvent]:
    logs = [
        "2025-01-01 INFO  Application started",
        "2025
````

**[5] tutorial/request-files**

````
value of `None`:

```python
from typing import Annotated

from fastapi import FastAPI, File, UploadFile

app = FastAPI()

@app.post("/files/")
async def create_file(file: Annotated[bytes | None, File()] = None):
    if not file:
        return {"message": "No file sent"}
    else:
        return {"file_size": len(file)}

@app.post("/uploadfile/")
async def create_upload_file(file: UploadFile | None = None):
    if not file:
        return {"message": "No upload file sent"}
    else:
        return {"filename": file.filename}
```

## `UploadFile` with Additional Metadata

You can also use `File()` with `UploadFile`, for example, to set additional metadata:

```python
from typing import Annotated

from fastapi import FastAPI, File, UploadFile

app = FastAPI()

@app.post("/files/")
async def create_file(file: Annotated[bytes, File(description="A file read as bytes")]):
    return {"file_size": len(file)}

@app.post("/uploadfile/")
async def create_upload_file(
    file: Annotated[UploadFile, File(description="A file read as UploadFile")],
):
    return {"filename": file.filename}
```

## Multiple File Uploads

It's possible to up
````

</details>

## 5. q092 · factual
**Q:** If I write my endpoint with plain def instead of async def, will a slow blocking call in it freeze the whole server?

**Expected:** No. A path operation function declared with normal def is run in an external threadpool that is then awaited, so it doesn't block the server.

**Answer:**

No. According to the docs, a path operation declared with normal `def` "is run in an external threadpool that is then awaited, instead of being called directly (as it would block the server)" [1]. So a slow blocking call inside a plain `def` endpoint runs off the main event loop and doesn't block the server.

```python
@app.get("/")
def results():
    results = some_library()  # blocking call; runs in the threadpool
    return results
```

The docs recommend this pattern when a third-party library doesn't support `await` [4]. The reverse case is the one to avoid: `async def` is preferred unless the function performs blocking I/O [1]. Blocking code inside `async def` is not moved to a threadpool, so it would block the event loop.

**Judge — key facts:**
- ✅ def path operations run in a threadpool — *The answer quotes the docs saying a normal def path operation "is run in an external threadpool," which states the fact directly.*
- ✅ they don't block the server — *The answer says a slow blocking call in a plain def endpoint "doesn't block the server," which matches the claim that def path operations don't block the server.*

**Judge — unsupported claims:** ['So a slow blocking call inside a plain `def` endpoint runs off the main event loop', 'Blocking code inside `async def` is not moved to a threadpool, so it would block the event loop.']

<details><summary>Passages</summary>

**[1] async**

````
.

## Conclusion

Let's see the same phrase from above:

> Modern versions of Python have support for **"asynchronous code"** using something called **"coroutines"**, with **`async` and `await`** syntax.

That should make more sense now. ✨

All that is what powers FastAPI (through Starlette) and what makes it have such an impressive performance.

## Very Technical Details

**Warning:**

You can probably skip this.

These are very technical details of how **FastAPI** works underneath.

If you have quite some technical knowledge (coroutines, threads, blocking, etc.) and are curious about how FastAPI handles `async def` vs normal `def`, go ahead.

### Path operation functions

When you declare a *path operation function* with normal `def` instead of `async def`, it is run in an external threadpool that is then awaited, instead of being called directly (as it would block the server).

If you are coming from another async framework that does not work in the way described above and you are used to defining trivial compute-only *path operation functions* with plain `def` for a tiny performance gain (about 100 nanoseconds), please note that in **FastAPI** the effect would be quite opposite. In these cases, it's better to use `async def` unless your *path operation functions* use code that performs blocking I/O (Input/Output: disk reading or writing, network communications.).

Still, in both situations, chances are that **FastAPI** will [still be faster](index.md#performance) than (or at least comparable to) your 
````

**[2] async**

````
operation functions* use code that performs blocking I/O (Input/Output: disk reading or writing, network communications.).

Still, in both situations, chances are that **FastAPI** will [still be faster](index.md#performance) than (or at least comparable to) your previous framework.

### Dependencies

The same applies for [dependencies](tutorial/dependencies/index.md). If a dependency is a standard `def` function instead of `async def`, it is run in the external threadpool.

### Sub-dependencies

You can have multiple dependencies and [sub-dependencies](tutorial/dependencies/sub-dependencies.md) requiring each other (as parameters of the function definitions), some of them might be created with `async def` and some with normal `def`. It would still work, and the ones created with normal `def` would be called on an external thread (from the threadpool) instead of being "awaited".

### Other utility functions

Any other utility function that you call directly can be created with normal `def` or `async def` and FastAPI won't affect the way you call it.

This is in contrast to the functions that FastAPI calls for you: *path operation functions* and dependencies.

If your utility function is a normal function with `def`, it will be called directly (as you write it in your code), not in a threadpool, if the function is created with `async def` then you should `await` that function when you call it in your code.

---

Again, these are very technical details that would probably be useful if you came searching for them.

Otherwise, you should be good with the guidelines from the section 
````

**[3] async**

````
t need to use `await` inside.

---

If you just don't know, use normal `def`.

---

**Note**: You can mix `def` and `async def` in your *path operation functions* as much as you need and define each one using the best option for you. FastAPI will do the right thing with them.

Anyway, in any of the cases above, FastAPI will still work asynchronously and be extremely fast.

But by following the steps above, it will be able to do some performance optimizations.

## Technical Details

Modern versions of Python have support for **"asynchronous code"** using something called **"coroutines"**, with **`async` and `await`** syntax.

Let's see that phrase by parts in the sections below:

* **Asynchronous Code**
* **`async` and `await`**
* **Coroutines**

## Asynchronous Code

Asynchronous code just means that the language 💬 has a way to tell the computer / program 🤖 that at some point in the code, it 🤖 will have to wait for *something else* to finish somewhere else. Let's say that *something else* is called "slow-file" 📝.

So, during that time, the computer can go and do some other work, while "slow-file" 📝 finishes.

Then the computer / program 🤖 will come back every time it has a chance because it's waiting again, or whenever it 🤖 finishes all the work it had at that point. And it 🤖 will see if any of the tasks it was waiting for have already finished, doing whatever it had to do.

Next
````

**[4] async**

````
# Concurrency and async / await

Details about the `async def` syntax for *path operation functions* and some background about asynchronous code, concurrency, and parallelism.

## In a hurry?

**TL;DR:** (too long; didn't read)

If you are using third party libraries that tell you to call them with `await`, like:

```Python
results = await some_library()
```

Then, declare your *path operation functions* with `async def` like:

```Python
@app.get("/")
async def read_results():
    results = await some_library()
    return results
```

**Note:**

You can only use `await` inside of functions created with `async def`.

---

If you are using a third party library that communicates with something (a database, an API, the file system, etc.) and doesn't have support for using `await`, (this is currently the case for most database libraries), then declare your *path operation functions* as normally, with just `def`, like:

```Python
@app.get("/")
def results():
    results = some_library()
    return results
```

---

If your application (somehow) doesn't have to communicate with anything else and wait for it to respond, use `async def`, even if you don't need to use `await` inside.

---

If you just don't know, use normal `def`.

---

**Note**: You can mix `def` and `async def` in your *path operation functions* as much as you need and define each one 
````

**[5] tutorial/dependencies/index**

````
async` or not to `async`

As dependencies will also be called by **FastAPI** (the same as your *path operation functions*), the same rules apply while defining your functions.

You can use `async def` or normal `def`.

And you can declare dependencies with `async def` inside of normal `def` *path operation functions*, or `def` dependencies inside of `async def` *path operation functions*, etc.

It doesn't matter. **FastAPI** will know what to do.

**Note:**

If you don't know, check the [Async: *"In a hurry?"*](../../async.md#in-a-hurry) section about `async` and `await` in the docs.

## Integrated with OpenAPI

All the request declarations, validations and requirements of your dependencies (and sub-dependencies) will be integrated in the same OpenAPI schema.

So, the interactive docs will have all the information from these dependencies too:

## Simple usage

If you look at it, *path operation functions* are declared to be used whenever a *path* and *operation* matches, and then **FastAPI** takes care of calling the function with the correct parameters, extracting the data from the request.

Actually, all (or most) of the web frameworks work in this same way.

You never call those functions directly. They are called by your framework (in this case, **FastAPI**).

With the Dependency Injection system, you can also tell **FastAPI** that your *path operation function* also "depends" on something 
````

</details>

## 6. q100 · multi-section
**Q:** My endpoints run CPU-heavy model inference. Should they be async def, and how do I make use of several CPU cores?

**Expected:** CPU-bound work like inference benefits from parallelism (multiple processes) rather than from async concurrency, which helps when there is a lot of waiting. To use several cores, run multiple worker processes with --workers.

**Answer:**

The provided context only partly answers this.

**Should the endpoint be `async def`?** The context doesn't address CPU-heavy inference directly. It says to use `async def` when the function awaits something, and that if you don't know, use a normal `def` [4]. Normal `def` functions are called on an external threadpool when FastAPI calls them as dependencies [3]. Code with `async def` should not use blocking calls, because blocking I/O inside it will stall the event loop, though the context doesn't state that explicitly.

```python
@app.post("/predict")
def predict(data: dict):
    return model.predict(data)  # CPU-bound work, plain def
```

**How to use several CPU cores?** The context says CPU-bound workloads like machine learning can benefit from parallelism and multiprocessing [1]. It points to the Deployment section for achieving this in production [1], but that section isn't in the provided passages, so I can't give the specifics from this context.

**Judge — key facts:**
- ✅ CPU-bound work benefits from parallelism/multiprocessing — *The answer states that CPU-bound workloads like machine learning can benefit from parallelism and multiprocessing, citing passage [1].*
- ❌ use multiple worker processes with --workers — *The answer never mentions the --workers option or running multiple worker processes; it only points to the Deployment section without naming the flag.*

**Judge — unsupported claims:** ['Code with async def should not use blocking calls because blocking I/O inside it will stall the event loop.', 'The example shows that a plain def endpoint running model.predict is the right choice for CPU-heavy inference; no passage says this.']

<details><summary>Passages</summary>

**[1] async**

````
lots of "matrix" and "vector" multiplications. Think of a huge spreadsheet with numbers and multiplying all of them together at the same time.
* **Deep Learning**: this is a sub-field of Machine Learning, so, the same applies. It's just that there is not a single spreadsheet of numbers to multiply, but a huge set of them, and in many cases, you use a special processor to build and / or use those models.

### Concurrency + Parallelism: Web + Machine Learning

With **FastAPI** you can take advantage of concurrency that is very common for web development (the same main attraction of NodeJS).

But you can also exploit the benefits of parallelism and multiprocessing (having multiple processes running in parallel) for **CPU bound** workloads like those in Machine Learning systems.

That, plus the simple fact that Python is the main language for **Data Science**, Machine Learning and especially Deep Learning, makes FastAPI a very good match for Data Science / Machine Learning web APIs and applications (among many others).

To see how to achieve this parallelism in production see the section about [Deployment](deployment/index.md).

## `async` and `await`

Modern versions of Python have a very intuitive way to define asynchronous code. This makes it look just like normal "sequential" code and do the "awaiting" for you at the right moments.

When there is an operation that will require waiting before giving the results and has support for these new Python features, you can code it like:

```Python
burgers = await get_burgers(2)
```

The key here is the `await`. It tells Python that it has to wait ⏸ for `get_
````

**[2] async**

````
:

```Python
# This won't work, because get_burgers was defined with: async def
burgers = get_burgers(2)
```

---

So, if you are using a library that tells you that you can call it with `await`, you need to create the *path operation functions* that use it with `async def`, like in:

```Python
@app.get("/burgers")
async def read_burgers():
    burgers = await get_burgers(2)
    return burgers
```

### More technical details

You might have noticed that `await` can only be used inside of functions defined with `async def`.

But at the same time, functions defined with `async def` have to be "awaited". So, functions with `async def` can only be called inside of functions defined with `async def` too.

So, about the egg and the chicken, how do you call the first `async` function?

If you are working with **FastAPI** you don't have to worry about that, because that "first" function will be your *path operation function*, and FastAPI will know how to do the right thing.

But if you want to use `async` / `await` without FastAPI, you can do it as well.

### Write your own async code

Starlette (and **FastAPI**) are based on [AnyIO](https://anyio.readthedocs.io/en/stable/), which makes it compatible with both Python's standard library [asyncio](https://docs.python.org
````

**[3] async**

````
operation functions* use code that performs blocking I/O (Input/Output: disk reading or writing, network communications.).

Still, in both situations, chances are that **FastAPI** will [still be faster](index.md#performance) than (or at least comparable to) your previous framework.

### Dependencies

The same applies for [dependencies](tutorial/dependencies/index.md). If a dependency is a standard `def` function instead of `async def`, it is run in the external threadpool.

### Sub-dependencies

You can have multiple dependencies and [sub-dependencies](tutorial/dependencies/sub-dependencies.md) requiring each other (as parameters of the function definitions), some of them might be created with `async def` and some with normal `def`. It would still work, and the ones created with normal `def` would be called on an external thread (from the threadpool) instead of being "awaited".

### Other utility functions

Any other utility function that you call directly can be created with normal `def` or `async def` and FastAPI won't affect the way you call it.

This is in contrast to the functions that FastAPI calls for you: *path operation functions* and dependencies.

If your utility function is a normal function with `def`, it will be called directly (as you write it in your code), not in a threadpool, if the function is created with `async def` then you should `await` that function when you call it in your code.

---

Again, these are very technical details that would probably be useful if you came searching for them.

Otherwise, you should be good with the guidelines from the section 
````

**[4] async**

````
# Concurrency and async / await

Details about the `async def` syntax for *path operation functions* and some background about asynchronous code, concurrency, and parallelism.

## In a hurry?

**TL;DR:** (too long; didn't read)

If you are using third party libraries that tell you to call them with `await`, like:

```Python
results = await some_library()
```

Then, declare your *path operation functions* with `async def` like:

```Python
@app.get("/")
async def read_results():
    results = await some_library()
    return results
```

**Note:**

You can only use `await` inside of functions created with `async def`.

---

If you are using a third party library that communicates with something (a database, an API, the file system, etc.) and doesn't have support for using `await`, (this is currently the case for most database libraries), then declare your *path operation functions* as normally, with just `def`, like:

```Python
@app.get("/")
def results():
    results = some_library()
    return results
```

---

If your application (somehow) doesn't have to communicate with anything else and wait for it to respond, use `async def`, even if you don't need to use `await` inside.

---

If you just don't know, use normal `def`.

---

**Note**: You can mix `def` and `async def` in your *path operation functions* as much as you need and define each one 
````

**[5] async**

````
t need to use `await` inside.

---

If you just don't know, use normal `def`.

---

**Note**: You can mix `def` and `async def` in your *path operation functions* as much as you need and define each one using the best option for you. FastAPI will do the right thing with them.

Anyway, in any of the cases above, FastAPI will still work asynchronously and be extremely fast.

But by following the steps above, it will be able to do some performance optimizations.

## Technical Details

Modern versions of Python have support for **"asynchronous code"** using something called **"coroutines"**, with **`async` and `await`** syntax.

Let's see that phrase by parts in the sections below:

* **Asynchronous Code**
* **`async` and `await`**
* **Coroutines**

## Asynchronous Code

Asynchronous code just means that the language 💬 has a way to tell the computer / program 🤖 that at some point in the code, it 🤖 will have to wait for *something else* to finish somewhere else. Let's say that *something else* is called "slow-file" 📝.

So, during that time, the computer can go and do some other work, while "slow-file" 📝 finishes.

Then the computer / program 🤖 will come back every time it has a chance because it's waiting again, or whenever it 🤖 finishes all the work it had at that point. And it 🤖 will see if any of the tasks it was waiting for have already finished, doing whatever it had to do.

Next
````

</details>

## 7. q002 · how-to
**Q:** How do I declare a URL argument that is not part of the path and that callers are allowed to leave out?

**Expected:** Declare it as a function parameter that is not in the path and give it a default of None (e.g. q: str | None = None); it becomes an optional query parameter.

**Answer:**

Declare it as a non-path parameter with a default value, typically `None`. Non-path parameters with a default are not required [5]. Setting the default to `None` makes the parameter optional [5]:

```python
@app.get("/items/{item_id}")
async def read_user_item(item_id: str, q: str | None = None):
    item = {"item_id": item_id}
    if q:
        item.update({"q": q})
    return item
```

The context shows this pattern for `short: bool = False` [5], and for `q: Annotated[str | None, Query(alias="item-query")] = None` [1]. The context does not show this exact example, so the code above is my adaptation of those patterns.

**Judge — key facts:**
- ❌ parameters not in the path are query parameters — *The answer calls the argument a non-path parameter but never states that such parameters are query parameters.*
- ✅ a default of None makes it optional — *The answer explicitly says that setting the default to None makes the parameter optional.*

**Judge — unsupported claims:** none

<details><summary>Passages</summary>

**[1] tutorial/path-params-numeric-validations**

````
declare all the same parameters as for `Query`.

For example, to declare a `title` metadata value for the path parameter `item_id` you can type:

```python
from typing import Annotated

from fastapi import FastAPI, Path, Query

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    item_id: Annotated[int, Path(title="The ID of the item to get")],
    q: Annotated[str | None, Query(alias="item-query")] = None,
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

**Note:**

A path parameter is always required because it has to be part of the URL path. Adding `None` to its type does not make it optional. A parameter declared with `Path` cannot have a default value.

## Order the parameters as you need

**Tip:**

This is probably not as important or necessary if you use `Annotated`.

Let's say that you want to declare the query parameter `q` as a required `str`.

And you don't need to declare anything else for that parameter, so you don't really need to use `Query`.

But you still need to use `Path` for the `item_id` path parameter. And you don't want to use `Annotated` for some reason.

Python will complain if you put a value with a "default" before a value that doesn't have a "default".

But you can re-order them, and have the value without a default (the 
````

**[2] tutorial/first-steps**

````
** that the function right below is in charge of handling requests that go to:

* the path `/`
* using a `get` operation (an HTTP GET method)

**Note: `@decorator` Info**

That `@something` syntax in Python is called a "decorator".

You put it on top of a function. Like a pretty decorative hat (I guess that's where the term came from).

A "decorator" takes the function below and does something with it.

In our case, this decorator tells **FastAPI** that the function below corresponds to the **path** `/` with an **operation** `get`.

It is the "**path operation decorator**".

You can also use the other operations:

* `@app.post()`
* `@app.put()`
* `@app.delete()`

And the more exotic ones:

* `@app.options()`
* `@app.head()`
* `@app.patch()`
* `@app.trace()`

**Tip:**

You are free to use each operation (HTTP method) as you wish.

**FastAPI** doesn't enforce any specific meaning.

The information here is presented as a guideline, not a requirement.

For example, when using GraphQL you normally perform all the actions using only `POST` operations.

### Step 4: define the **path operation function**

This is our "**path operation function**":

* **path**: is `/`.
* **operation**: is `get`.
* **function**: is the function below the "decorator" (below `@app.
````

**[3] tutorial/bigger-applications**

````
_id]["name"], "item_id": item_id}

@router.put(
    "/{item_id}",
    tags=["custom"],
    responses={403: {"description": "Operation forbidden"}},
)
async def update_item(item_id: str):
    if item_id != "plumbus":
        raise HTTPException(
            status_code=403, detail="You can only update the item: plumbus"
        )
    return {"item_id": item_id, "name": "The great Plumbus"}
```

As the path of each *path operation* has to start with `/`, like in:

```Python
@router.get("/{item_id}")
async def read_item(item_id: str): ...
```

...the prefix must not include a final `/`.

So, the prefix in this case is `/items`.

We can also add a list of `tags` and extra `responses` that will be applied to all the *path operations* included in this router.

And we can add a list of `dependencies` that will be added to all the *path operations* in the router and will be executed/solved for each request made to them.

**Tip:**

Note that, much like [dependencies in *path operation decorators*](dependencies/dependencies-in-path-operation-decorators.md), no value will be passed to your *path operation function*.

The end result is that the item paths are now:

* `/items/`
* `/items/{item_id}`

...as we 
````

**[4] tutorial/first-steps**

````
`
/items/foo
```

**Note:**

A "path" is also commonly called an "endpoint" or a "route".

While building an API, the "path" is the main way to separate "concerns" and "resources".

#### Operation

"Operation" here refers to one of the HTTP "methods".

One of:

* `POST`
* `GET`
* `PUT`
* `DELETE`

...and the more exotic ones:

* `OPTIONS`
* `HEAD`
* `PATCH`
* `TRACE`

In the HTTP protocol, you can communicate to each path using one (or more) of these "methods".

---

When building APIs, you normally use these specific HTTP methods to perform a specific action.

Normally you use:

* `POST`: to create data.
* `GET`: to read data.
* `PUT`: to update data.
* `DELETE`: to delete data.

So, in OpenAPI, each of the HTTP methods is called an "operation".

We are going to call them "**operations**" too.

#### Define a *path operation decorator*

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

The `@app.get("/")` tells **FastAPI** that the function right below is in charge of handling requests that go to:

* the path `/`
* using a `get` operation (an HTTP GET method)

**Note: `@decorator` Info**

That `@something` syntax in Python is called a "decorator".


````

**[5] tutorial/query-params**

````
= None, short: bool = False
):
    item = {"item_id": item_id, "owner_id": user_id}
    if q:
        item.update({"q": q})
    if not short:
        item.update(
            {"description": "This is an amazing item that has a long description"}
        )
    return item
```

## Required query parameters

When you declare a default value for non-path parameters (for now, we have only seen query parameters), then it is not required.

If you don't want to add a specific value but just make it optional, set the default as `None`.

But when you want to make a query parameter required, you can just not declare any default value:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/items/{item_id}")
async def read_user_item(item_id: str, needy: str):
    item = {"item_id": item_id, "needy": needy}
    return item
```

Here the query parameter `needy` is a required query parameter of type `str`.

If you open in your browser a URL like:

```
http://127.0.0.1:8000/items/foo-item
```

...without adding the required parameter `needy`, you will see an error like:

```JSON
{
  "detail": [
    {
      "type": "missing",
      "loc": [
        "query",
        "needy"
      ],
      "msg": "Field required",
      "input": null
    }
  ]
}
```

As `needy` is a required parameter, you would 
````

</details>

## 8. q020 · how-to
**Q:** How can I change the response clients get when their request data is invalid, for instance to return plain text?

**Expected:** Register your own handler for RequestValidationError with @app.exception_handler(RequestValidationError); it receives the request and the exception and returns your response (e.g. PlainTextResponse).

**Answer:**

You can override the default validation error response by registering your own handler for `RequestValidationError` with `@app.exception_handler(RequestValidationError)`. The handler receives the `Request` and the exception [4]. To return plain text, return a `PlainTextResponse` from that handler, as in this example [2][5]:

```python
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import PlainTextResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI()

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    message = "Validation errors:"
    for error in exc.errors():
        message += f"\nField: {error['loc']}, Error: {error['msg']}"
    return PlainTextResponse(message, status_code=400)
```

With this handler, a request to `/items/foo` returns plain text instead of the default JSON error [5]. Note that the example builds the message from each error's `loc` and `msg` rather than converting the whole exception to a string, because the exception contains file and line information that could leak details about your system [1].

**Judge — key facts:**
- ❌ FastAPI raises RequestValidationError for invalid data — *The answer names RequestValidationError as the exception to handle but never states that FastAPI raises it when request data is invalid.*
- ✅ override it with @app.exception_handler(RequestValidationError) — *The answer states the override pattern: registering a handler with @app.exception_handler(RequestValidationError).*

**Judge — unsupported claims:** none

<details><summary>Passages</summary>

**[1] tutorial/handling-errors**

````
as `fastapi.responses` just as a convenience for you, the developer. But most of the available responses come directly from Starlette.

**Warning:**

Have in mind that the `RequestValidationError` contains the information of the file name and line where the validation error happens so that you can show it in your logs with the relevant information if you want to.

But that means that if you just convert it to a string and return that information directly, you could be leaking a bit of information about your system, that's why here the code extracts and shows each error independently.

### Use the `RequestValidationError` body

The `RequestValidationError` contains the `body` it received with invalid data.

You could use it while developing your app to log the body and debug it, return it to the user, etc.

```python
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI()

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content=jsonable_encoder({"detail": exc.errors(), "body": exc.body}),
    )

class Item(BaseModel):
    title: str
    size: int

@app.post("/items/")
async def create_item(item: Item):
    return item
`
````

**[2] tutorial/handling-errors**

````
RequestValidationError
from fastapi.responses import PlainTextResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI()

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    return PlainTextResponse(str(exc.detail), status_code=exc.status_code)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    message = "Validation errors:"
    for error in exc.errors():
        message += f"\nField: {error['loc']}, Error: {error['msg']}"
    return PlainTextResponse(message, status_code=400)

@app.get("/items/{item_id}")
async def read_item(item_id: int):
    if item_id == 3:
        raise HTTPException(status_code=418, detail="Nope! I don't like 3.")
    return {"item_id": item_id}
```

**Note: Technical Details**

You could also use `from starlette.responses import PlainTextResponse`.

**FastAPI** provides the same `starlette.responses` as `fastapi.responses` just as a convenience for you, the developer. But most of the available responses come directly from Starlette.

**Warning:**

Have in mind that the `RequestValidationError` contains the information of the file name and line where the validation error happens so 
````

**[3] advanced/custom-response**

````
## `PlainTextResponse`

Takes some text or bytes and returns a plain text response.

```python
from fastapi import FastAPI
from fastapi.responses import PlainTextResponse

app = FastAPI()

@app.get("/", response_class=PlainTextResponse)
async def main():
    return "Hello World"
```

### `JSONResponse`

Takes some data and returns an `application/json` encoded response.

This is the default response used in **FastAPI**, as you read above.

**Note: Technical Details**

But if you declare a response model or return type, that will be used directly to serialize the data to JSON, and a response with the right media type for JSON will be returned directly, without using the `JSONResponse` class.

This is the ideal way to get the best performance.

### `RedirectResponse`

Returns an HTTP redirect. Uses a 307 status code (Temporary Redirect) by default.

You can return a `RedirectResponse` directly:

```python
from fastapi import FastAPI
from fastapi.responses import RedirectResponse

app = FastAPI()

@app.get("/typer")
async def redirect_typer():
    return RedirectResponse("https://typer.tiangolo.com")
```

---

Or you can use it in the `response_class` parameter:

```python
from fastapi import FastAPI
from fastapi.responses import RedirectResponse

app = FastAPI()

@app.
````

**[4] tutorial/handling-errors**

````
the default JSON responses when you `raise` an `HTTPException` and when the request has invalid data.

You can override these exception handlers with your own.

### Override request validation exceptions

When a request contains invalid data, **FastAPI** internally raises a `RequestValidationError`.

And it also includes a default exception handler for it.

To override it, import the `RequestValidationError` and use it with `@app.exception_handler(RequestValidationError)` to decorate the exception handler.

The exception handler will receive a `Request` and the exception.

```python
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import PlainTextResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI()

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    return PlainTextResponse(str(exc.detail), status_code=exc.status_code)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    message = "Validation errors:"
    for error in exc.errors():
        message += f"\nField: {error['loc']}, Error: {error['msg']}"
    return PlainTextResponse(message, status_code=400)

@app.get("/items/{item_id}")
async def read_item(item_id: 
````

**[5] tutorial/handling-errors**

````
error['loc']}, Error: {error['msg']}"
    return PlainTextResponse(message, status_code=400)

@app.get("/items/{item_id}")
async def read_item(item_id: int):
    if item_id == 3:
        raise HTTPException(status_code=418, detail="Nope! I don't like 3.")
    return {"item_id": item_id}
```

Now, if you go to `/items/foo`, instead of getting the default JSON error with:

```JSON
{
    "detail": [
        {
            "loc": [
                "path",
                "item_id"
            ],
            "msg": "value is not a valid integer",
            "type": "type_error.integer"
        }
    ]
}
```

you will get a text version, with:

```
Validation errors:
Field: ('path', 'item_id'), Error: Input should be a valid integer, unable to parse string as an integer
```

### Override the `HTTPException` error handler

The same way, you can override the `HTTPException` handler.

For example, you could want to return a plain text response instead of JSON for these errors:

```python
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import PlainTextResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI()

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler
````

</details>

## 9. q030 · factual
**Q:** I need to run heavy number crunching that doesn't have to share memory with the API process. Is BackgroundTasks the right tool?

**Expected:** Probably not; for heavy computation that does not need the same process, a bigger tool like Celery with a job queue (RabbitMQ, Redis) is a better fit.

**Answer:**

No, based on the context, `BackgroundTasks` is not the right tool for that case. The docs say that if you need heavy background computation and don't need it to run in the same process (you don't need to share memory, variables, etc.), a bigger tool like Celery is more suitable, since it can run background tasks across multiple processes and servers [1][2]. `BackgroundTasks` is intended for small background tasks, such as sending an email notification, where you need to access variables and objects from the same FastAPI app [2].

**Judge — key facts:**
- ❌ BackgroundTasks runs in the same process — *The answer never states that BackgroundTasks runs in the same process; it only says Celery runs across processes and that BackgroundTasks is for accessing variables in the same app, which is at most a hint.*
- ✅ use a tool like Celery for heavy work — *The answer explicitly recommends a bigger tool like Celery for heavy background computation that doesn't need to run in the same process.*

**Judge — unsupported claims:** none

<details><summary>Passages</summary>

**[1] tutorial/background-tasks**

````
generated at the *path operation function* will write a message using the `email` path parameter.

## Technical Details

The class `BackgroundTasks` comes directly from [`starlette.background`](https://starlette.dev/background/).

It is imported/included directly into FastAPI so that you can import it from `fastapi` and avoid accidentally importing the alternative `BackgroundTask` (without the `s` at the end) from `starlette.background`.

By only using `BackgroundTasks` (and not `BackgroundTask`), it's then possible to use it as a *path operation function* parameter and have **FastAPI** handle the rest for you, just like when using the `Request` object directly.

It's still possible to use `BackgroundTask` alone in FastAPI, but you have to create the object in your code and return a Starlette `Response` including it.

You can see more details in [Starlette's official docs for Background Tasks](https://starlette.dev/background/).

## Caveat

If you need to perform heavy background computation and you don't necessarily need it to be run by the same process (for example, you don't need to share memory, variables, etc), you might benefit from using other bigger tools like [Celery](https://docs.celeryq.dev).

They tend to require more complex configurations, a message/job queue manager, like RabbitMQ or Redis, but they allow you to run background tasks in multiple processes, and especially, in multiple servers.

But if you need to access variables and objects from the same **FastAPI** app, or you need to perform small background 
````

**[2] tutorial/background-tasks**

````
configurations, a message/job queue manager, like RabbitMQ or Redis, but they allow you to run background tasks in multiple processes, and especially, in multiple servers.

But if you need to access variables and objects from the same **FastAPI** app, or you need to perform small background tasks (like sending an email notification), you can simply just use `BackgroundTasks`.

## Recap

Import and use `BackgroundTasks` with parameters in *path operation functions* and dependencies to add background tasks.

````

**[3] async**

````
lots of "matrix" and "vector" multiplications. Think of a huge spreadsheet with numbers and multiplying all of them together at the same time.
* **Deep Learning**: this is a sub-field of Machine Learning, so, the same applies. It's just that there is not a single spreadsheet of numbers to multiply, but a huge set of them, and in many cases, you use a special processor to build and / or use those models.

### Concurrency + Parallelism: Web + Machine Learning

With **FastAPI** you can take advantage of concurrency that is very common for web development (the same main attraction of NodeJS).

But you can also exploit the benefits of parallelism and multiprocessing (having multiple processes running in parallel) for **CPU bound** workloads like those in Machine Learning systems.

That, plus the simple fact that Python is the main language for **Data Science**, Machine Learning and especially Deep Learning, makes FastAPI a very good match for Data Science / Machine Learning web APIs and applications (among many others).

To see how to achieve this parallelism in production see the section about [Deployment](deployment/index.md).

## `async` and `await`

Modern versions of Python have a very intuitive way to define asynchronous code. This makes it look just like normal "sequential" code and do the "awaiting" for you at the right moments.

When there is an operation that will require waiting before giving the results and has support for these new Python features, you can code it like:

```Python
burgers = await get_burgers(2)
```

The key here is the `await`. It tells Python that it has to wait ⏸ for `get_
````

**[4] tutorial/background-tasks**

````
# Background Tasks

You can define background tasks to be run *after* returning a response.

This is useful for operations that need to happen after a request, but that the client doesn't really have to be waiting for the operation to complete before receiving the response.

This includes, for example:

* Email notifications sent after performing an action:
    * As connecting to an email server and sending an email tends to be "slow" (several seconds), you can return the response right away and send the email notification in the background.
* Processing data:
    * For example, let's say you receive a file that must go through a slow process, you can return a response of "Accepted" (HTTP 202) and process the file in the background.

## Using `BackgroundTasks`

First, import `BackgroundTasks` and define a parameter in your *path operation function* with a type declaration of `BackgroundTasks`:

```python
from fastapi import BackgroundTasks, FastAPI

app = FastAPI()

def write_notification(email: str, message=""):
    with open("log.txt", mode="w") as email_file:
        content = f"notification for {email}: {message}"
        email_file.write(content)

@app.post("/send-notification/{email}")
async def send_notification(email: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(write_notification, email, message="some notification")
    return {"message": "Notification sent in the background"}
```

**FastAPI** will create the object of type `BackgroundTasks` for you and pass it as that parameter.

## Create a task function

Create a function 
````

**[5] async**

````
[Ketrina Thompson](https://www.instagram.com/ketrinadrawsalot). 🎨

---

In this scenario of the parallel burgers, you are a computer / program 🤖 with two processors (you and your crush), both waiting 🕙 and dedicating their attention ⏯ to be "waiting on the counter" 🕙 for a long time.

The fast food store has 8 processors (cashiers/cooks). While the concurrent burgers store might have had only 2 (one cashier and one cook).

But still, the final experience is not the best. 😞

---

This would be the parallel equivalent story for burgers. 🍔

For a more "real life" example of this, imagine a bank.

Up to recently, most of the banks had multiple cashiers 👨‍💼👨‍💼👨‍💼👨‍💼 and a big line 🕙🕙🕙🕙🕙🕙🕙🕙.

All of the cashiers doing all the work with one client after the other 👨‍💼⏯.

And you have to wait 🕙 in the line for a long time or you lose your turn.

You probably wouldn't want to take your crush 😍 with you to run errands at the bank 🏦.

### Burger Conclusion

In this scenario of "fast food burgers with your crush", as there is a lot of waiting 🕙, it makes a lot more sense to have a concurrent system ⏸🔀⏯.

This is the case for most of the web applications.

Many, many users, but your server is waiting 🕙 for their not-so-good connection to send their requests.

And then waiting 🕙 again for the responses to come back.

This "waiting" 🕙 is measured in microseconds, but still, summing it all, it's a lot of waiting in the end.

That's why it makes a lot of sense to use asynchronous ⏸🔀⏯ code for web APIs.

This kind of asyn
````

</details>

## 10. q035 · factual
**Q:** I'm coming from Flask. What does FastAPI use in place of Blueprints to split routes across files?

**Expected:** APIRouter, which you can think of as a mini FastAPI class: it supports the same options (parameters, responses, dependencies, tags).

**Answer:**

FastAPI uses **`APIRouter`** in place of Flask's Blueprints. The docs state that "If you come from Flask, this would be the equivalent of Flask's Blueprints" [1]. Routers are included in the main app with `app.include_router()` [4], and they can also be nested inside other routers [3].

```python
from fastapi import FastAPI
from .routers import items, users

app = FastAPI()
app.include_router(users.router)
app.include_router(items.router)
```

[4]

**Judge — key facts:**
- ✅ APIRouter is the equivalent of Blueprints — *The answer names APIRouter as the replacement for Blueprints and quotes the passage calling it the equivalent of Flask's Blueprints.*
- ❌ it supports the same options as FastAPI — *The answer never says that APIRouter supports the same options as FastAPI.*

**Judge — unsupported claims:** none

<details><summary>Passages</summary>

**[1] tutorial/bigger-applications**

````
# Bigger Applications - Multiple Files

If you are building an application or a web API, it's rarely the case that you can put everything in a single file.

**FastAPI** provides a convenience tool to structure your application while keeping all the flexibility.

**Note:**

If you come from Flask, this would be the equivalent of Flask's Blueprints.

## An example file structure

Let's say you have a file structure like this:

```
.
├── app
│   ├── __init__.py
│   ├── main.py
│   ├── dependencies.py
│   └── routers
│   │   ├── __init__.py
│   │   ├── items.py
│   │   └── users.py
│   └── internal
│       ├── __init__.py
│       └── admin.py
```

**Tip:**

There are several `__init__.py` files: one in each directory or subdirectory.

This is what allows importing code from one file into another.

For example, in `app/main.py` you could have a line like:

```
from app.routers import items
```

* The `app` directory contains everything. And it has an empty file `app/__init__.py`, so it is a "Python package" (a collection of "Python modules"): `app`.
* It contains an `app/main.py` file. As it is inside a Python package (a directory with a file `__init__.py`), it is a "module" of that package: `app.main`.
* There's also an `app/dependencies.py` file
````

**[2] tutorial/bigger-applications**

````
= "app.main:app"
```

that is equivalent to importing like:

```python
from app.main import app
```

That way the `fastapi` command will know where to find your app.

**Note:**

You could also pass the path to the command, like:

```console
$ uv run fastapi dev app/main.py
```

But you would have to remember to pass the correct path every time you call the `fastapi` command.

Additionally, other tools might not be able to find it, for example the [VS Code Extension](../editor-support.md) or [FastAPI Cloud](https://fastapicloud.com), so it is recommended to use the `entrypoint` in `pyproject.toml`.

## Check the automatic API docs

Now, run your app:

```console
$ uv run fastapi dev

INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

And open the docs at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

You will see the automatic API docs, including the paths from all the submodules, using the correct paths (and prefixes) and the correct tags:

## Include the same router multiple times with different `prefix`

You can also use `.include_router()` multiple times with the *same* router using different prefixes.

This could be useful, for example, to expose the same API under different prefixes, e.g. `
````

**[3] tutorial/bigger-applications**

````
## Include the same router multiple times with different `prefix`

You can also use `.include_router()` multiple times with the *same* router using different prefixes.

This could be useful, for example, to expose the same API under different prefixes, e.g. `/api/v1` and `/api/latest`.

This is an advanced usage that you might not really need, but it's there in case you do.

## Include an `APIRouter` in another

The same way you can include an `APIRouter` in a `FastAPI` application, you can include an `APIRouter` in another `APIRouter` using:

```Python
router.include_router(other_router)
```

You can do this before or after including `router` in the `FastAPI` app. FastAPI will still include the *path operations* from `other_router` in routing and OpenAPI.

The same applies to *path operations* added later to the routers. They will be visible through the earlier inclusion too.

**Warning: Technical Details**

Avoid directly mutating `router.routes` after including a router. FastAPI treats router inclusion as live, so the original router and its routes remain part of routing and OpenAPI generation.

Use documented APIs such as path operation decorators and `.include_router()` to add routes and routers.

Treat `router.routes` as a lower-level route tree that can contain route definitions and included routers, and avoid relying on it as a flat list of final path operations.

````

**[4] tutorial/bigger-applications**

````
let's see the module at `app/main.py`.

Here's where you import and use the class `FastAPI`.

This will be the main file in your application that ties everything together.

And as most of your logic will now live in its own specific module, the main file will be quite simple.

### Import `FastAPI`

You import and create a `FastAPI` class as normally.

And we can even declare [global dependencies](dependencies/global-dependencies.md) that will be combined with the dependencies for each `APIRouter`:

File `app/main.py`:

```python
from fastapi import Depends, FastAPI

from .dependencies import get_query_token, get_token_header
from .internal import admin
from .routers import items, users

app = FastAPI(dependencies=[Depends(get_query_token)])

app.include_router(users.router)
app.include_router(items.router)
app.include_router(
    admin.router,
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(get_token_header)],
    responses={418: {"description": "I'm a teapot"}},
)

@app.get("/")
async def root():
    return {"message": "Hello Bigger Applications!"}
```

### Import the `APIRouter`

Now we import the other submodules that have `APIRouter`s:

File `app/main.py`:

```python
from fastapi import Depends, FastAPI

from .dependencies import 
````

**[5] alternatives**

````
-ins.

This decoupling of parts, and being a "microframework" that could be extended to cover exactly what is needed was a key feature that I wanted to keep.

Given the simplicity of Flask, it seemed like a good match for building APIs. The next thing to find was a "Django REST Framework" for Flask.

**Tip: Inspired **FastAPI** to**

Be a micro-framework. Making it easy to mix and match the tools and parts needed.

Have a simple and easy to use routing system.

### [Requests](https://requests.readthedocs.io)

**FastAPI** is not actually an alternative to **Requests**. Their scope is very different.

It would actually be common to use Requests *inside* of a FastAPI application.

But still, FastAPI got quite some inspiration from Requests.

**Requests** is a library to *interact* with APIs (as a client), while **FastAPI** is a library to *build* APIs (as a server).

They are, more or less, at opposite ends, complementing each other.

Requests has a very simple and intuitive design, it's very easy to use, with sensible defaults. But at the same time, it's very powerful and customizable.

That's why, as said in the official website:

> Requests is one of the most downloaded Python packages of all time

The way you use it is very simple. For example, to do a `GET` request, you would write:

```Python
response = requests.get("http://example.com/some/url")
```

The FastAPI counterpart API *path operation* could look like:

``
````

</details>

## 11. q062 · how-to
**Q:** A proxy exposes my app under /api/v1 and removes that prefix before forwarding. What do I configure so the generated docs still work?

**Expected:** Run the server with --root-path /api/v1 (fastapi run --root-path); root_path is the ASGI mechanism that tells the app its public prefix, so the docs and OpenAPI use it.

**Answer:**

Run the server with the `--root-path` option, which matches the prefix your proxy exposes:

```bash
fastapi run --root-path /api/v1
```

Keep your app code unchanged, with routes defined as if the app were at the root, such as `/app` [2]. The proxy strips the prefix before forwarding, so the app still sees `/app` [2].

Don't set `root_path` in `FastAPI()`. In FastAPI 0.145.0 and earlier it could be set there, but that parameter is now deprecated in favor of `fastapi run --root-path /api/v1` [4].

With this setup, FastAPI uses the `root_path` to create the default OpenAPI `server`, so the docs UI works through the proxy at `/api/v1/docs` [3]. The docs UI served directly at `/docs` without the prefix is not expected to work, because it is meant to be accessed through the proxy [1][3].

**Judge — key facts:**
- ✅ use the --root-path option — *The answer explicitly tells the user to run the server with the `--root-path` option (`fastapi run --root-path /api/v1`).*
- ❌ root_path comes from the ASGI spec — *The answer never mentions the ASGI spec or say where root_path comes from in that sense.*

**Judge — unsupported claims:** none

<details><summary>Passages</summary>

**[1] advanced/behind-a-proxy**

````
/127.0.0.1:8000/app` it shows the `root_path` of `/api/v1`, taken from the option `--root-path`.

And now open the URL with the port for Traefik, including the path prefix: [http://127.0.0.1:9999/api/v1/app](http://127.0.0.1:9999/api/v1/app).

We get the same response:

```JSON
{
    "message": "Hello World",
    "root_path": "/api/v1"
}
```

but this time at the URL with the prefix path provided by the proxy: `/api/v1`.

Of course, the idea here is that everyone would access the app through the proxy, so the version with the path prefix `/api/v1` is the "correct" one.

And the version without the path prefix (`http://127.0.0.1:8000/app`), provided by the server directly, would be exclusively for the _proxy_ (Traefik) to access it.

That demonstrates how the Proxy (Traefik) uses the path prefix and how the server uses the `root_path` from the option `--root-path`.

### Check the docs UI

But here's the fun part. ✨

The "official" way to access the app would be through the proxy with the path prefix that we defined. So, as we would expect, if you try the docs UI served by the server directly, without the path prefix in the URL, it won't work, because it expects to be accessed through the proxy.

You 
````

**[2] advanced/behind-a-proxy**

````
add a layer on top (the proxy) that would put your **FastAPI** application under a path like `/api/v1`.

In this case, the original path `/app` would actually be served at `/api/v1/app`.

Even though all your code is written assuming there's just `/app`.

```python
from fastapi import FastAPI, Request

app = FastAPI()

@app.get("/app")
def read_main(request: Request):
    return {"message": "Hello World", "root_path": request.scope.get("root_path")}
```

And the proxy would be **"stripping"** the **path prefix** on the fly before transmitting the request to the server, keeping your application convinced that it is being served at `/app`, so that you don't have to update all your code to include the prefix `/api/v1`.

Up to here, everything would work as normally.

But then, when you open the integrated docs UI (the frontend), it would expect to get the OpenAPI schema at `/openapi.json`, instead of `/api/v1/openapi.json`.

So, the frontend (that runs in the browser) would try to reach `/openapi.json` and wouldn't be able to get the OpenAPI schema.

Because we have a proxy with a path prefix of `/api/v1` for our app, the frontend needs to fetch the OpenAPI schema at `/api/v1/openapi.json`.

```mermaid
graph LR

browser("
````

**[3] advanced/behind-a-proxy**

````
way to access the app would be through the proxy with the path prefix that we defined. So, as we would expect, if you try the docs UI served by the server directly, without the path prefix in the URL, it won't work, because it expects to be accessed through the proxy.

You can check it at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs):

But if we access the docs UI at the "official" URL using the proxy with port `9999`, at `/api/v1/docs`, it works correctly! 🎉

You can check it at [http://127.0.0.1:9999/api/v1/docs](http://127.0.0.1:9999/api/v1/docs):

Right as we wanted it. ✔️

This is because FastAPI uses this `root_path` to create the default `server` in OpenAPI with the URL provided by `root_path`.

## Additional servers

**Warning:**

This is a more advanced use case. Feel free to skip it.

By default, **FastAPI** will create a `server` in the OpenAPI schema with the URL for the `root_path`.

But you can also provide other alternative `servers`, for example if you want *the same* docs UI to interact with both a staging and a production environment.

If you pass a custom list of `servers` and there's a `root_path` (because your API lives behind a proxy), **FastAPI** will insert a "server" with this 
````

**[4] advanced/behind-a-proxy**

````
"/api/v1"
}
```

**Warning: Deprecated `root_path` parameter**

In FastAPI 0.145.0 and earlier, `root_path` could also be configured in `FastAPI()`. This parameter is now deprecated because its behavior was not consistent with the server configuration. Use `fastapi run --root-path /api/v1` instead.

## About proxies with a stripped path prefix

Keep in mind that a proxy with stripped path prefix is only one of the ways to configure it.

Probably in many cases the default will be that the proxy doesn't have a stripped path prefix.

In a case like that (without a stripped path prefix), the proxy would listen on something like `https://myawesomeapp.com`, and then if the browser goes to `https://myawesomeapp.com/api/v1/app` and your server listens on `http://127.0.0.1:8000` the proxy (without a stripped path prefix) would access the server at the same path: `http://127.0.0.1:8000/api/v1/app`.

## Testing locally with Traefik

You can easily run the experiment locally with a stripped path prefix using [Traefik](https://docs.traefik.io/).

[Download Traefik](https://github.com/traefik/traefik/releases), it's a single binary, you can extract the compressed file and run it directly from the terminal.

Then create a file `traefik.toml` with:


````

**[5] advanced/behind-a-proxy**

````
want *the same* docs UI to interact with both a staging and a production environment.

If you pass a custom list of `servers` and there's a `root_path` (because your API lives behind a proxy), **FastAPI** will insert a "server" with this `root_path` at the beginning of the list.

For example, using the same `fastapi run --root-path /api/v1` server configuration:

```python
from fastapi import FastAPI, Request

app = FastAPI(
    servers=[
        {"url": "https://stag.example.com", "description": "Staging environment"},
        {"url": "https://prod.example.com", "description": "Production environment"},
    ],
)

@app.get("/app")
def read_main(request: Request):
    return {"message": "Hello World", "root_path": request.scope.get("root_path")}
```

Will generate an OpenAPI schema like:

```JSON
{
    "openapi": "3.1.0",
    // More stuff here
    "servers": [
        {
            "url": "/api/v1"
        },
        {
            "url": "https://stag.example.com",
            "description": "Staging environment"
        },
        {
            "url": "https://prod.example.com",
            "description": "Production environment"
        }
    ],
    "paths": {
            // More stuff here
    }
}
```

**Tip:**

Notice the auto-generated server with a `url
````

</details>

## 12. q021 · how-to
**Q:** In the JWT login example, how are user passwords stored and checked?

**Expected:** With pwdlib: create a PasswordHash instance with recommended settings (Argon2), use one helper to hash a password from the user and another to verify a received password against the stored hash.

**Answer:**

The context says passwords are stored as hashes, not plaintext. Passage 5 notes that the code never contains the plaintext password "secret" and only has the hashed version [5]. Hashing turns the password into a string that cannot be converted back to the original, and the same input always produces the same output [4]. This protects users if the database is stolen, since the thief gets only hashes [4].

On login, the endpoint calls an authentication step with the form's username and password. If no user is found, it raises a 401 "Incorrect username or password" error [2]. The context does not show the function that compares the submitted password against the stored hash, so I can't describe that step in more detail.

**Judge — key facts:**
- ❌ use pwdlib's PasswordHash with recommended settings — *The answer never mentions pwdlib, PasswordHash, or recommended settings; it only says the context doesn't show the comparison step.*
- ❌ Argon2 is the recommended algorithm — *The answer does not mention Argon2 or any hashing algorithm.*
- ❌ one function hashes, another verifies against the stored hash — *The answer explicitly says it cannot describe the function that compares the submitted password against the stored hash, so it does not state that one function hashes and another verifies.*

**Judge — unsupported claims:** none

<details><summary>Passages</summary>

**[1] tutorial/security/oauth2-jwt**

````
# OAuth2 with Password (and hashing), Bearer with JWT tokens

Now that we have all the security flow, let's make the application actually secure, using JWT (JSON Web Tokens) tokens and secure password hashing.

This code is something you can actually use in your application, save the password hashes in your database, etc.

We are going to start from where we left in the previous chapter and increment it.

## About JWT

JWT means "JSON Web Tokens".

It's a standard to codify a JSON object in a long dense string without spaces. It looks like this:

```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c
```

It is not encrypted, so, anyone could recover the information from the contents.

But it's signed. So, when you receive a token that you issued, you can verify that it was you who issued it.

That way, you can create a token with an expiration of, let's say, 1 week. And then when the user comes back the next day with the token, you know that user is still logged in to your system.

After a week, the token will be expired and the user will not be authorized and will have to sign in again to get a new token. And if the user (or a third party) tried to 
````

**[2] tutorial/security/oauth2-jwt**

````
fake_users_db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return Token(access_token=access_token, token_type="bearer")

@app.get("/users/me/")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    return current_user

@app.get("/users/me/items/")
async def read_own_items(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return [{"item_id": "Foo", "owner": current_user.username}]
```

### Technical details about the JWT "subject" `sub`

The JWT specification says that there's a key `sub`, with the subject of the token.

It's optional to use it, but that's where you would put the user's identification, so we are using it here.

JWT might be used for other things apart from identifying a user and allowing them to perform operations directly on your API.

For example, you could identify a "car" or a "blog post".


````

**[3] tutorial/security/oauth2-jwt**

````
it, but that's where you would put the user's identification, so we are using it here.

JWT might be used for other things apart from identifying a user and allowing them to perform operations directly on your API.

For example, you could identify a "car" or a "blog post".

Then you could add permissions about that entity, like "drive" (for the car) or "edit" (for the blog).

And then, you could give that JWT token to a user (or bot), and they could use it to perform those actions (drive the car, or edit the blog post) without even needing to have an account, just with the JWT token your API generated for that.

Using these ideas, JWT can be used for way more sophisticated scenarios.

In those cases, several of those entities could have the same ID, let's say `foo` (a user `foo`, a car `foo`, and a blog post `foo`).

So, to avoid ID collisions, when creating the JWT token for the user, you could prefix the value of the `sub` key, e.g. with `username:`. So, in this example, the value of `sub` could have been: `username:johndoe`.

The important thing to keep in mind is that the `sub` key should have a unique identifier across the entire application, and it should be a string.

## Check it

Run the server and go to the docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

You'll see the user interface like:

Authorize the application the same way as before.

Using the credentials:

User
````

**[4] tutorial/security/oauth2-jwt**

````
the user comes back the next day with the token, you know that user is still logged in to your system.

After a week, the token will be expired and the user will not be authorized and will have to sign in again to get a new token. And if the user (or a third party) tried to modify the token to change the expiration, you would be able to discover it, because the signatures would not match.

If you want to play with JWT tokens and see how they work, check [https://jwt.io](https://jwt.io/).

## Install `PyJWT`

We need to install `PyJWT` to generate and verify the JWT tokens in Python.

Add `pyjwt` to your project:

```console
$ uv add pyjwt

---> 100%
```

**Note:**

If you are planning to use digital signature algorithms like RSA or ECDSA, you should install the cryptography library dependency `pyjwt[crypto]`.

You can read more about it in the [PyJWT Installation docs](https://pyjwt.readthedocs.io/en/latest/installation.html).

## Password hashing

"Hashing" means converting some content (a password in this case) into a sequence of bytes (just a string) that looks like gibberish.

Whenever you pass exactly the same content (exactly the same password) you get exactly the same gibberish.

But you cannot convert from the gibberish back to the password.

### Why use password hashing

If your database is stolen, the thief won't have your users' plaintext passwords, only the hashes.

So, the thief 
````

**[5] tutorial/security/oauth2-jwt**

````
: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

You'll see the user interface like:

Authorize the application the same way as before.

Using the credentials:

Username: `johndoe`
Password: `secret`

**Tip:**

Notice that nowhere in the code is the plaintext password "`secret`", we only have the hashed version.

Call the endpoint `/users/me/`, you will get the response as:

```JSON
{
  "username": "johndoe",
  "email": "johndoe@example.com",
  "full_name": "John Doe",
  "disabled": false
}
```

If you open the developer tools, you could see how the data sent only includes the token, the password is only sent in the first request to authenticate the user and get that access token, but not afterwards:

**Note:**

Notice the header `Authorization`, with a value that starts with `Bearer `.

## Advanced usage with `scopes`

OAuth2 has the notion of "scopes".

You can use them to add a specific set of permissions to a JWT token.

Then you can give this token to a user directly or a third party, to interact with your API with a set of restrictions.

You can learn how to use them and how they are integrated into **FastAPI** later in the **Advanced User Guide**.

## Recap

With what you have seen up to now, you can set up a secure **FastAPI** application using standards like OAuth2 and JWT.

In almost any framework handling the 
````

</details>

## 13. q077 · factual
**Q:** Should I build my image on top of tiangolo/uvicorn-gunicorn-fastapi?

**Expected:** No. That official FastAPI base image is deprecated; build your own image from the official Python image instead.

**Answer:**

No. The docs say there's no reason to use a base Docker image now that Uvicorn and the `fastapi` command support `--workers`. The base image existed because Uvicorn once couldn't manage and restart dead workers, so Gunicorn was needed alongside it [3]. Instead, build your own image. If you need multiple workers, use the `--workers` command line option [3].

**Judge — key facts:**
- ❌ the tiangolo/uvicorn-gunicorn-fastapi image is deprecated — *The answer never says the tiangolo/uvicorn-gunicorn-fastapi image is deprecated; it only says there is no reason to use a base image, which is not the same claim.*
- ❌ build from the official Python image — *The answer says to build your own image but never mentions building from the official Python image.*

**Judge — unsupported claims:** none

<details><summary>Passages</summary>

**[1] index**

````
//fastapi.tiangolo.com/async/#in-a-hurry).

### Run it

Run the server with:

```console
$ uv run fastapi dev

 ╭────────── FastAPI CLI - Development mode ───────────╮
 │                                                     │
 │  Serving at: http://127.0.0.1:8000                  │
 │                                                     │
 │  API docs: http://127.0.0.1:8000/docs               │
 │                                                     │
 │  Running in development mode, for production use:   │
 │                                                     │
 │  fastapi run                                        │
 │                                                     │
 ╰─────────────────────────────────────────────────────╯

INFO:     Will watch for changes in these directories: ['/home/user/code/awesomeapp']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [2248755] using WatchFiles
INFO:     Started server process [2248757]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

 About the command `fastapi dev`...

The command `fastapi dev` reads your `main.py` file automatically, detects the **FastAPI** app in it, and starts a server using [Uvicorn](https://uvicorn.dev).

By default, `fastapi dev` will start with auto-reload enabled for local development.

You can read more about it in the [FastAPI CLI docs](https://fastapi.tiangolo.com/fastapi-cli/).

### Check it

Open your browser at [http://127.0.0.1:8000/items/5?q=some
````

**[2] benchmarks**

````
.
    * You wouldn't write an application in Uvicorn directly. That would mean that your code would have to include more or less, at least, all the code provided by Starlette (or **FastAPI**). And if you did that, your final application would have the same overhead as having used a framework and minimizing your app code and bugs.
    * If you are comparing Uvicorn, compare it against Daphne, Hypercorn, uWSGI, etc. Application servers.
* **Starlette**:
    * Will have the next best performance, after Uvicorn. In fact, Starlette uses Uvicorn to run. So, it probably can only get "slower" than Uvicorn by having to execute more code.
    * But it provides you the tools to build simple web applications, with routing based on paths, etc.
    * If you are comparing Starlette, compare it against Sanic, Flask, Django, etc. Web frameworks (or microframeworks).
* **FastAPI**:
    * The same way that Starlette uses Uvicorn and cannot be faster than it, **FastAPI** uses Starlette, so it cannot be faster than it.
    * FastAPI provides more features on top of Starlette. Features that you almost always need when building APIs, like data validation and serialization. And by using it, you get automatic documentation for free (the automatic documentation doesn't even add overhead to running applications, it is generated on startup).
    * If you didn't use FastAPI and used Starlette directly (or another tool, like Sanic, Flask, Responder, etc) you would have to implement all the data validation and serialization yourself. So, your final application would still have the same overhead as if it was built 
````

**[3] deployment/docker**

````
If you are using **Kubernetes** (or others) and you are already setting **replication** at the cluster level, with multiple **containers**. In those cases, you are better off **building an image from scratch** as described above: [Build a Docker Image for FastAPI](#build-a-docker-image-for-fastapi).

And if you need to have multiple workers, you can simply use the `--workers` command line option.

**Note: Technical Details**

The Docker image was created when Uvicorn didn't support managing and restarting dead workers, so it was needed to use Gunicorn with Uvicorn, which added quite some complexity, just to have Gunicorn manage and restart the Uvicorn worker processes.

But now that Uvicorn (and the `fastapi` command) support using `--workers`, there's no reason to use a base Docker image instead of building your own (it's pretty much the same amount of code 😅).

## Deploy the Container Image

After having a Container (Docker) Image there are several ways to deploy it.

For example:

* With **Docker Compose** in a single server
* With a **Kubernetes** cluster
* With a Docker Swarm Mode cluster
* With another tool like Nomad
* With a cloud service that takes your container image and deploys it

## Docker Image with `uv`

If you are using [uv](https://github.com/astral-sh/uv) to install and manage your project, you can follow their [uv Docker guide](https://docs.astral.sh/uv/guides/integration/docker
````

**[4] tutorial/index**

````
i`, you can install with `uv add "fastapi[standard-no-fastapi-cloud-cli]"`.

**Details: Using `pip` instead**

If you prefer to manage a virtual environment and packages manually, create and activate a virtual environment and then install FastAPI with `pip install "fastapi[standard]"`.

Read the [Virtual Environments guide](https://tiangolo.com/guides/virtual-environments/) for the detailed steps.

## AI Agent Skills

FastAPI includes an official skill for AI coding agents. It is bundled with the package, so its guidance stays aligned with the version of FastAPI installed in your project and updates when you update FastAPI.

After installing FastAPI in your project, you can install the skill with [Library Skills](https://library-skills.io):

```bash
uvx library-skills
```

**Note:**

`uvx` is an alias for `uv tool run`. It runs Library Skills in a temporary, isolated environment while Library Skills scans the packages installed in your project.

The skill is compatible with Codex, Claude Code, Cursor, GitHub Copilot, Gemini CLI, Pi, OpenCode, and most other coding agents. For Claude Code, select `.claude/skills` when asked where to install the skill.

See [Develop with AI](../ai-development.md) for more details.

## Advanced User Guide

There is also an **Advanced User Guide** that you can read later after this **Tutorial - User Guide**.

The **Advanced User Guide** builds on this one, uses the same concepts, and teaches you some extra features.

But you should first read the **
````

**[5] index**

````
icorn as [one of the fastest Python frameworks available](https://www.techempower.com/benchmarks/#section=test&runid=7464e520-0dc2-473d-bd34-dbdfd7e85911&hw=ph&test=query&l=zijzen-7), only below Starlette and Uvicorn themselves (used internally by FastAPI). (*)

To understand more about it, see the section [Benchmarks](https://fastapi.tiangolo.com/benchmarks/).

## Dependencies

FastAPI depends on Pydantic and Starlette.

### `standard` Dependencies

When you install FastAPI with `uv add "fastapi[standard]"` it comes with the `standard` group of optional dependencies:

Used by Pydantic:

* [`email-validator`](https://github.com/JoshData/python-email-validator) - for email validation.

Used by Starlette:

* [`httpx2`](https://pydantic.dev/docs/httpx2/) (or `httpx`) - Used by the `TestClient`.
* [`jinja2`](https://jinja.palletsprojects.com) - Required if you want to use the default template configuration.
* [`python-multipart`](https://github.com/Kludex/python-multipart) - Required if you want to support form "parsing" (converting the string that comes from an HTTP request into Python data), with `request.
````

</details>

## 14. q019 · factual
**Q:** What is the difference between the HTTPException in fastapi and the one in starlette?

**Expected:** FastAPI's HTTPException inherits from Starlette's; the only difference is that FastAPI's accepts any JSON-able data in detail, while Starlette's accepts only strings.

**Answer:**

FastAPI's `HTTPException` inherits from Starlette's `HTTPException`. The only difference is that FastAPI's version accepts any JSON-able data for the `detail` field, while Starlette's only accepts strings [3].

You can keep raising FastAPI's `HTTPException` in your code, but when you register an exception handler, you should register it for Starlette's `HTTPException`. That way, handlers also catch Starlette-internal or plug-in raises of Starlette's `HTTPException` [1]. Starlette's version is typically imported under an alias to avoid a name clash:

```python
from fastapi import FastAPI, HTTPException
from fastapi.exception_handlers import http_exception_handler
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI()

@app.exception_handler(StarletteHTTPException)
async def custom_http_exception_handler(request, exc):
    print(f"OMG! An HTTP error!: {repr(exc)}")
    return await http_exception_handler(request, exc)
```

[1]

**Judge — key facts:**
- ✅ FastAPI's inherits from Starlette's — *The answer states that FastAPI's HTTPException inherits from Starlette's HTTPException, matching passage 3.*
- ✅ FastAPI's detail accepts any JSON-able data — *The answer says FastAPI's version accepts any JSON-able data for detail, matching passage 3.*
- ✅ Starlette's detail only accepts strings — *The answer says Starlette's version only accepts strings for detail, matching passage 3.*

**Judge — unsupported claims:** none

<details><summary>Passages</summary>

**[1] tutorial/handling-errors**

````
can keep raising **FastAPI**'s `HTTPException` as normally in your code.

But when you register an exception handler, you should register it for Starlette's `HTTPException`.

This way, if any part of Starlette's internal code, or a Starlette extension or plug-in, raises a Starlette `HTTPException`, your handler will be able to catch and handle it.

In this example, to be able to have both `HTTPException`s in the same code, Starlette's exceptions is renamed to `StarletteHTTPException`:

```Python
from starlette.exceptions import HTTPException as StarletteHTTPException
```

### Reuse **FastAPI**'s exception handlers

If you want to use the exception along with the same default exception handlers from  **FastAPI**, you can import and reuse the default exception handlers from `fastapi.exception_handlers`:

```python
from fastapi import FastAPI, HTTPException
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI()

@app.exception_handler(StarletteHTTPException)
async def custom_http_exception_handler(request, exc):
    print(f"OMG! An HTTP error!: {repr(exc)}")
    return await http_exception_handler(request, exc)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler
````

**[2] tutorial/handling-errors**

````
RequestValidationError
from fastapi.responses import PlainTextResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI()

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    return PlainTextResponse(str(exc.detail), status_code=exc.status_code)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    message = "Validation errors:"
    for error in exc.errors():
        message += f"\nField: {error['loc']}, Error: {error['msg']}"
    return PlainTextResponse(message, status_code=400)

@app.get("/items/{item_id}")
async def read_item(item_id: int):
    if item_id == 3:
        raise HTTPException(status_code=418, detail="Nope! I don't like 3.")
    return {"item_id": item_id}
```

**Note: Technical Details**

You could also use `from starlette.responses import PlainTextResponse`.

**FastAPI** provides the same `starlette.responses` as `fastapi.responses` just as a convenience for you, the developer. But most of the available responses come directly from Starlette.

**Warning:**

Have in mind that the `RequestValidationError` contains the information of the file name and line where the validation error happens so 
````

**[3] tutorial/handling-errors**

````
detail": exc.errors(), "body": exc.body}),
    )

class Item(BaseModel):
    title: str
    size: int

@app.post("/items/")
async def create_item(item: Item):
    return item
```

Now try sending an invalid item like:

```JSON
{
  "title": "towel",
  "size": "XL"
}
```

You will receive a response telling you that the data is invalid containing the received body:

```JSON
{
  "detail": [
    {
      "loc": [
        "body",
        "size"
      ],
      "msg": "value is not a valid integer",
      "type": "type_error.integer"
    }
  ],
  "body": {
    "title": "towel",
    "size": "XL"
  }
}
```

#### FastAPI's `HTTPException` vs Starlette's `HTTPException`

**FastAPI** has its own `HTTPException`.

And **FastAPI**'s `HTTPException` error class inherits from Starlette's `HTTPException` error class.

The only difference is that **FastAPI**'s `HTTPException` accepts any JSON-able data for the `detail` field, while Starlette's `HTTPException` only accepts strings for it.

So, you can keep raising **FastAPI**'s `HTTPException` as normally in your code.

But when you register an exception handler, you should register it for Starlette's `HTTPException`.

This way, if any part of Starlette's internal code, or a Starlette 
````

**[4] alternatives**

````
type hints.

That makes it extremely intuitive.

It is comparable to Marshmallow. Although it's faster than Marshmallow in benchmarks. And as it is based on the same Python type hints, the editor support is great.

**Tip: **FastAPI** uses it to**

Handle all the data validation, data serialization and automatic model documentation (based on JSON Schema).

**FastAPI** then takes that JSON Schema data and puts it in OpenAPI, apart from all the other things it does.

### [Starlette](https://starlette.dev/)

Starlette is a lightweight ASGI (The new standard for building asynchronous Python web applications) framework/toolkit, which is ideal for building high-performance asyncio services.

It is very simple and intuitive. It's designed to be easily extensible, and have modular components.

It has:

* Seriously impressive performance.
* WebSocket support.
* In-process background tasks.
* Lifespan support for application startup and shutdown.
* Test client built on HTTPX.
* CORS, GZip, Static Files, Streaming responses.
* Session and Cookie support.
* 100% test coverage.
* 100% type annotated codebase.
* Few hard dependencies.

Starlette is currently the fastest Python framework tested. Only surpassed by Uvicorn, which is not a framework, but a server.

Starlette provides all the basic web microframework functionality.

But it doesn't provide automatic data validation, serialization or documentation.

That's one of the main things that **FastAPI** adds on top, all based on Python type hints (using Pydantic). That, plus the dependency injection system, security utilities, OpenAPI sc
````

**[5] benchmarks**

````
).
    * If you didn't use FastAPI and used Starlette directly (or another tool, like Sanic, Flask, Responder, etc) you would have to implement all the data validation and serialization yourself. So, your final application would still have the same overhead as if it was built using FastAPI. And in many cases, this data validation and serialization is the biggest amount of code written in applications.
    * So, by using FastAPI you are saving development time, bugs, lines of code, and you would probably get the same performance (or better) you would if you didn't use it (as you would have to implement it all in your code).
    * If you are comparing FastAPI, compare it against a web application framework (or set of tools) that provides data validation, serialization and documentation, like Flask-apispec, NestJS, Molten, etc. Frameworks with integrated automatic data validation, serialization and documentation.

````

</details>

## 15. q025 · how-to
**Q:** How can a dependency give every request the same HTTP client, opened when the app boots and closed when it stops?

**Expected:** Write a dependency that yields the client and use it with Depends(..., scope="lifespan"); FastAPI calls it once at startup, shares it across requests and runs the cleanup after yield at shutdown.

**Answer:**

Use a dependency with `yield` and `scope="lifespan"`. FastAPI opens the client once at startup, shares it with every request, and closes it at shutdown [3][4].

```python
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from httpx2 import AsyncClient

app = FastAPI()

@asynccontextmanager
async def github_client():
    async with AsyncClient(base_url="https://api.github.com") as client:
        yield client

GitHubClient = Annotated[AsyncClient, Depends(github_client, scope="lifespan")]

@app.get("/release")
async def read_release(github: GitHubClient):
    response = await github.get("/repos/fastapi/fastapi/releases/latest")
    response.raise_for_status()
    return response.json()["tag_name"]
```

The `async with` block opens the client, and `yield` makes it available to requests. When the app shuts down, the block exits and closes the client [3][4]. If you run multiple worker processes, each worker has its own client [4].

**Judge — key facts:**
- ✅ use Depends with scope="lifespan" — *The answer says to use a dependency with yield and scope="lifespan" and shows Depends(github_client, scope="lifespan").*
- ✅ it is called once at startup and shared — *The answer says FastAPI opens the client once at startup and shares it with every request.*
- ✅ cleanup after yield runs at shutdown — *The answer says that at shutdown the async with block exits and closes the client, which is the cleanup after yield.*

**Judge — unsupported claims:** none

<details><summary>Passages</summary>

**[1] advanced/advanced-dependencies**

````
can get stuck if it needs another session while still holding one that will only be closed at the end of the request.

For example, imagine a shared `Depends(get_session, max_concurrency=1, use_cache=False)` used twice in the same request.

The first call creates a session. The second call waits for it to close. But the first session can't close until the request finishes, and the request is waiting for the second call.

Two requests can also get stuck if one holds a session while waiting for another resource, and the other holds that resource while waiting for a session.

If your requests need several resources, acquire them in the same order. FastAPI applies each limit separately, it doesn't reserve all the resources a request will need in advance.

## Dependencies with `yield`, `HTTPException`, `except` and Background Tasks

**Warning:**

You most probably don't need these technical details.

These details are useful mainly if you had a FastAPI application older than 0.121.0 and you are facing issues with dependencies with `yield`.

Dependencies with `yield` have evolved over time to account for the different use cases and to fix some issues, here's a summary of what has changed.

### Dependencies with `yield` and `scope`

In version 0.121.0, FastAPI added support for `Depends(scope="function")` for dependencies with `yield`.

Using `Depends(scope="function")`, the exit code after `yield` is executed right after the *path operation function* is finished, before the response is sent back to the client.

And when using `Depends(scope="request")` (the default), the exit code after `yield` is executed after the response is 
````

**[2] advanced/advanced-dependencies**

````
This is true even though they all use the same `get_session` function.

Reusing the same `SessionDep` in another application also shares the limit, as long as both applications run in the same event loop. This includes mounted applications.

For example, if two applications use this `SessionDep` for the same database pool, together they can have up to five sessions open through this dependency.

If the applications use separate pools and need independent limits, create a separate `Depends()` object for each application.

### Close the session before allowing another one

In this example, `get_session` uses `yield`. The session counts toward the limit until the exit code finishes closing it.

The dependency's `scope` determines when that exit code runs:

* With `scope="request"`, the default, it runs after the response is sent.
* With `scope="function"`, it runs after the *path operation function* finishes, before sending the response.
* With `scope="lifespan"`, it runs at application shutdown. Requests share the value created at startup. If you share a database pool this way and want to limit concurrent sessions, put `max_concurrency` on the dependency that gives each request a session, not on the one with `scope="lifespan"`.

You can read more about [early exit and scope](../tutorial/dependencies/dependencies-with-yield.md#early-exit-and-scope).

For a dependency without `yield`, the call counts toward the limit only until the function finishes.

If you use a request-scoped dependency with `yield` in a WebSocket handler, it counts toward the limit until the handler exits and the dependency's exit code finishes.

**Note:**

Reusing a [cache
````

**[3] tutorial/dependencies/dependencies-with-yield**

````
yields, and runs cleanup when the dependency's scope ends.

For example, you can share an HTTP client across requests with a lifespan dependency.

```python
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from httpx2 import AsyncClient

app = FastAPI()

@asynccontextmanager
async def github_client():
    async with AsyncClient(base_url="https://api.github.com") as client:
        yield client

GitHubClient = Annotated[AsyncClient, Depends(github_client, scope="lifespan")]

@app.get("/release")
async def read_release(github: GitHubClient):
    response = await github.get("/repos/fastapi/fastapi/releases/latest")
    response.raise_for_status()
    return response.json()["tag_name"]
```

Here FastAPI opens one client at startup and closes it at shutdown. With the default request scope, each request that uses the dependency gets a fresh client.

You can leave off the decorator when you write a dependency just for FastAPI. Use the decorator if you also want to call the same function in a `with` or `async with` block.

### Using context managers in dependencies with `yield`

**Warning:**

This is, more or less, an "advanced" idea.

If you are just starting with **FastAPI** you might want to skip it for now.

In Python, you can create Context Managers 
````

**[4] advanced/lifespan**

````
, then [`/release-notes`](http://127.0.0.1:8000/release-notes) to read about that release.

### Choose what runs at startup

`Depends(github_client, scope="lifespan")` tells FastAPI to call `github_client()` once at startup. The `async with` block opens the client, and `yield` makes it available to requests. At shutdown the block exits and closes the client. If you run [multiple worker processes](../deployment/server-workers.md), each worker has its own client.

A lifespan dependency can itself depend on other lifespan dependencies. Here, `github_client()` needs the GitHub API URL, so it declares `github_api_url` with `scope="lifespan"` too. FastAPI gets the URL first and passes it to `github_client()`.

Both *path operations* declare `get_latest_release()` through `ReleaseDep`. This regular dependency uses the shared client to fetch the release on each request, so a newly published version appears without restarting the app.

To test both routes with a known release, see [Testing Lifespan Dependencies](testing-lifespan.md).

### Run a dependency for the whole application

Sometimes you want to run a task at startup even if no endpoint needs its return value. For example, the [SQL tutorial](../tutorial/sql-databases.md#create-database-tables-on-startup) registers the function that creates the tables as an application dependency.

```Python
app = FastAPI(dependencies=[Depends(create_db_and_
````

**[5] advanced/advanced-dependencies**

````
same time.

For example, your database might have a limited number of connections available. You could make new requests wait before creating a session, until another request finishes using its session.

You can do this with `max_concurrency` in `Depends()`.

Let's update the `SessionDep` alias from the [SQL databases tutorial](../tutorial/sql-databases.md):

```Python
SessionDep = Annotated[Session, Depends(get_session, max_concurrency=5)]
```

Now, up to **five requests** can have a database session open through this dependency at the same time.

If another request needs a session, it waits until one of those sessions is closed.

While waiting, it **doesn't occupy a worker thread**, so those threads are available to run other code.

The value must be a positive integer. The default is `None`, which means that FastAPI doesn't limit how many times the dependency can run at the same time.

### Share the limit between routes

All the routes in that example use the same `SessionDep` alias, so they share the limit of five sessions.

To share a limit, reuse the **same `Depends()` object**, for example in an `Annotated` alias like this one.

If you write a new `Depends(get_session, max_concurrency=5)` for each route, each one will have its own limit of five. This is true even though they all use the same `get_session` function.

Reusing the same `SessionDep` in another application also shares the limit, as long as both applications run in the same event loop. This includes mounted applications.

For example, if two applications use this `SessionDep` 
````

</details>
