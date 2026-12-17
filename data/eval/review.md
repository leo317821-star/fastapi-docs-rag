# Evaluation set review

For each question, check that it is natural, that the expected answer is right and complete according to the linked sections, and that the gold sections are the right ones. Reply with the ids to change or drop.

### q001 · factual · easy

**Q:** My list endpoint has skip and limit with defaults 0 and 10. If a client calls it with only ?skip=20, what value does limit get?

**Expected:** limit keeps its default value, 10; only skip is taken from the URL (20).

**Key facts:**
- limit falls back to its default of 10
- skip becomes 20 from the URL

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/query-params#defaults](https://fastapi.tiangolo.com/tutorial/query-params/#defaults)

> `limit=10`: because that was the default value

### q002 · how-to · easy

**Q:** How do I declare a URL argument that is not part of the path and that callers are allowed to leave out?

**Expected:** Declare it as a function parameter that is not in the path and give it a default of None (e.g. q: str | None = None); it becomes an optional query parameter.

**Key facts:**
- parameters not in the path are query parameters
- a default of None makes it optional

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/query-params#optional-parameters](https://fastapi.tiangolo.com/tutorial/query-params/#optional-parameters)

> you can declare optional query parameters, by setting their default to `None`

### q003 · factual · medium

**Q:** For a bool query flag such as short, which strings in the URL count as true and what happens with something like ?short=maybe?

**Expected:** 1, True, true, on and yes (in any letter case) become True; 0, false, off and no become False; an empty or unrecognized value such as maybe returns a 422 validation error.

**Key facts:**
- 1, true, on and yes in any case are True
- 0, false, off, no are False
- unrecognized values give a 422 error

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/query-params#query-parameter-type-conversion](https://fastapi.tiangolo.com/tutorial/query-params/#query-parameter-type-conversion)

> http://127.0.0.1:8000/items/foo?short=yes
> produces a `422` validation error

### q004 · factual · easy

**Q:** I have a route for /users/me and another for /users/{user_id}. Why does it matter which one I write first?

**Expected:** Path operations are evaluated in order, so /users/me must be declared before /users/{user_id}; otherwise the parameterized route would also match /users/me, treating "me" as a user_id.

**Key facts:**
- path operations are matched in declaration order
- /users/me must be declared first

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/path-params#order-matters](https://fastapi.tiangolo.com/tutorial/path-params/#order-matters)

> Because *path operations* are evaluated in order

### q005 · how-to · medium

**Q:** How can I limit a path variable to a fixed set of allowed names, like a few model names, and have the docs show the options?

**Expected:** Create a class that inherits from StrEnum with the allowed values and annotate the path parameter with it; the docs then show the available values.

**Key facts:**
- subclass StrEnum (a Python Enum)
- annotate the path parameter with the enum class
- the interactive docs list the allowed values

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/path-params#predefined-values](https://fastapi.tiangolo.com/tutorial/path-params/#predefined-values) or [tutorial/path-params#create-an-enum-class](https://fastapi.tiangolo.com/tutorial/path-params/#create-an-enum-class) or [tutorial/path-params#check-the-docs](https://fastapi.tiangolo.com/tutorial/path-params/#check-the-docs)

> you can use a standard Python `Enum` (Enumeration)
> Import `StrEnum` and create a subclass that inherits from it.

### q006 · how-to · medium

**Q:** My route has to capture something like home/johndoe/myfile.txt, slashes included, in a single variable. How do I do that?

**Expected:** Use Starlette's path convertor in the route, /files/{file_path:path}; the :path suffix makes the parameter match a whole path. OpenAPI cannot document it, but it works.

**Key facts:**
- use the :path convertor, e.g. {file_path:path}
- it comes from Starlette
- OpenAPI does not document it as containing a path

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/path-params#path-convertor](https://fastapi.tiangolo.com/tutorial/path-params/#path-convertor) or [tutorial/path-params#openapi-support](https://fastapi.tiangolo.com/tutorial/path-params/#openapi-support)

> /files/{file_path:path}

### q007 · vague · easy

**Q:** when I open /items/3 it works but /items/foo spits out some json error about parsing. whats going on?

**Expected:** item_id is declared as an int, so FastAPI validates it; "foo" cannot be parsed as an integer, so it returns an error with type int_parsing explaining the input is not a valid integer.

**Key facts:**
- the parameter is declared as int
- FastAPI validates the type and returns an error
- error type int_parsing

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/path-params#data-validation](https://fastapi.tiangolo.com/tutorial/path-params/#data-validation)

> which is not an `int`

### q008 · factual · easy

**Q:** Which HTTP methods are meant for requests where the client sends data in the body?

**Expected:** POST (the most common), PUT, DELETE or PATCH.

**Key facts:**
- POST is the most common
- PUT, DELETE and PATCH also send data

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/body#request-body](https://fastapi.tiangolo.com/tutorial/body/#request-body)

> you should use one of: `POST` (the most common), `PUT`, `DELETE` or `PATCH`

### q009 · factual · medium

**Q:** If one function takes an argument whose name appears in the route, a Pydantic model argument and a plain str argument, where does FastAPI get each one from?

**Expected:** The one declared in the path comes from the path, the Pydantic model comes from the request body, and the singular-type argument (str) is a query parameter.

**Key facts:**
- names in the path are path parameters
- singular types are query parameters
- Pydantic models are the request body

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/body#request-body-path-query-parameters](https://fastapi.tiangolo.com/tutorial/body/#request-body-path-query-parameters)

> it will be interpreted as a **query** parameter
> it will be interpreted as a request **body**

### q010 · factual · easy

**Q:** What does FastAPI do when the JSON a client posts doesn't match my model, for example a string where a number is expected?

**Expected:** It validates the data and, if it is invalid, returns a clear error that says exactly where and what the incorrect data was.

**Key facts:**
- the body is validated against the model
- the error points to where the data is wrong

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/body#results](https://fastapi.tiangolo.com/tutorial/body/#results)

> If the data is invalid, it will return a nice and clear error

### q011 · how-to · medium

**Q:** How do I reject a search text shorter than 3 or longer than 50 characters while keeping it optional?

**Expected:** Wrap the type in Annotated with Query(min_length=3, max_length=50) and keep the default None: q: Annotated[str | None, Query(min_length=3, max_length=50)] = None.

**Key facts:**
- use Query inside Annotated
- min_length=3 and max_length=50
- default None keeps it optional

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/query-params-str-validations#add-more-validations](https://fastapi.tiangolo.com/tutorial/query-params-str-validations/#add-more-validations) or [tutorial/query-params-str-validations#add-query-to-annotated-in-the-q-parameter](https://fastapi.tiangolo.com/tutorial/query-params-str-validations/#add-query-to-annotated-in-the-q-parameter)

> You can also add a parameter `min_length`:
> set the parameter `max_length` to `50`

### q012 · factual · hard

**Q:** Why is Annotated[str, Query(default="rick")] = "morty" not allowed?

**Expected:** When Query is used inside Annotated you cannot use Query's default parameter; the function parameter's default is the default. Otherwise it would be ambiguous whether the default is "rick" or "morty".

**Key facts:**
- Query inside Annotated cannot take default
- use the function parameter default instead
- it would be ambiguous

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/query-params-str-validations#query-as-the-default-value-or-in-annotated](https://fastapi.tiangolo.com/tutorial/query-params-str-validations/#query-as-the-default-value-or-in-annotated)

> you cannot use the `default` parameter for `Query`

### q013 · factual · easy

**Q:** From which FastAPI release can I put parameter metadata in Annotated?

**Expected:** Version 0.95.0; older versions give errors with Annotated.

**Key facts:**
- Annotated support arrived in 0.95.0

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/query-params-str-validations#import-query-and-annotated](https://fastapi.tiangolo.com/tutorial/query-params-str-validations/#import-query-and-annotated) or [tutorial/dependencies/index#create-a-dependency-or-dependable](https://fastapi.tiangolo.com/tutorial/dependencies/#create-a-dependency-or-dependable) or [tutorial/path-params-numeric-validations#import-path](https://fastapi.tiangolo.com/tutorial/path-params-numeric-validations/#import-path)

> in version 0.95.0

### q014 · how-to · medium

**Q:** My signup endpoint returns the created user, but the plaintext password shows up in the response. How do I keep it out?

**Expected:** Use a separate output model without the password (e.g. UserOut) as response_model, or annotate the return type with a base model that lacks the password; FastAPI filters the response to the declared fields.

**Key facts:**
- declare an output model without the password
- FastAPI filters out fields not in the response model

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/response-model#add-an-output-model](https://fastapi.tiangolo.com/tutorial/response-model/#add-an-output-model) or [tutorial/response-model#return-type-and-data-filtering](https://fastapi.tiangolo.com/tutorial/response-model/#return-type-and-data-filtering)

> We can instead create an input model with the plaintext password and an output model without it:

### q015 · factual · easy

**Q:** If I annotate the function's return type with one model and also pass a different response_model, which does FastAPI use?

**Expected:** response_model takes priority; the return annotation is then only for the editor and type checkers.

**Key facts:**
- response_model wins over the return type

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/response-model#response-model-priority](https://fastapi.tiangolo.com/tutorial/response-model/#response-model-priority)

> the `response_model` will take priority and be used by FastAPI

### q016 · how-to · medium

**Q:** How do I avoid sending back fields that were never stored and only have their model default values?

**Expected:** Set response_model_exclude_unset=True in the path operation decorator; only values that were actually set are returned.

**Key facts:**
- use response_model_exclude_unset=True
- it goes in the path operation decorator

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/response-model#use-the-response-model-exclude-unset-parameter](https://fastapi.tiangolo.com/tutorial/response-model/#use-the-response-model-exclude-unset-parameter) or [tutorial/response-model#response-model-encoding-parameters](https://fastapi.tiangolo.com/tutorial/response-model/#response-model-encoding-parameters)

> `response_model_exclude_unset=True`

### q017 · factual · hard

**Q:** With exclude-unset enabled, if the stored item explicitly has tax equal to its default value, is tax in the response?

**Expected:** Yes. Pydantic knows the value was set explicitly rather than taken from the default, so it is included.

**Key facts:**
- explicitly set values are included even if equal to the default

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/response-model#data-with-the-same-values-as-the-defaults](https://fastapi.tiangolo.com/tutorial/response-model/#data-with-the-same-values-as-the-defaults)

> they were set explicitly (instead of taken from the defaults)

### q018 · unanswerable · medium

**Q:** Which argument of HTTPException sets the log level used when the error is raised?

**Expected:** I don't know based on the FastAPI docs.

*Notes:* plausible: HTTPException has no log-level option in the docs

### q019 · factual · medium

**Q:** What is the difference between the HTTPException in fastapi and the one in starlette?

**Expected:** FastAPI's HTTPException inherits from Starlette's; the only difference is that FastAPI's accepts any JSON-able data in detail, while Starlette's accepts only strings.

**Key facts:**
- FastAPI's inherits from Starlette's
- FastAPI's detail accepts any JSON-able data
- Starlette's detail only accepts strings

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/handling-errors#fastapis-httpexception-vs-starlettes-httpexception](https://fastapi.tiangolo.com/tutorial/handling-errors/#fastapis-httpexception-vs-starlettes-httpexception)

> accepts any JSON-able data for the `detail` field

### q020 · how-to · medium

**Q:** How can I change the response clients get when their request data is invalid, for instance to return plain text?

**Expected:** Register your own handler for RequestValidationError with @app.exception_handler(RequestValidationError); it receives the request and the exception and returns your response (e.g. PlainTextResponse).

**Key facts:**
- FastAPI raises RequestValidationError for invalid data
- override it with @app.exception_handler(RequestValidationError)

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/handling-errors#override-request-validation-exceptions](https://fastapi.tiangolo.com/tutorial/handling-errors/#override-request-validation-exceptions) or [tutorial/handling-errors#use-the-requestvalidationerror-body](https://fastapi.tiangolo.com/tutorial/handling-errors/#use-the-requestvalidationerror-body) or [tutorial/handling-errors#reuse-fastapis-exception-handlers](https://fastapi.tiangolo.com/tutorial/handling-errors/#reuse-fastapis-exception-handlers)

> use it with `@app.exception_handler(RequestValidationError)`

### q021 · how-to · hard

**Q:** In the JWT login example, how are user passwords stored and checked?

**Expected:** With pwdlib: create a PasswordHash instance with recommended settings (Argon2), use one helper to hash a password from the user and another to verify a received password against the stored hash.

**Key facts:**
- use pwdlib's PasswordHash with recommended settings
- Argon2 is the recommended algorithm
- one function hashes, another verifies against the stored hash

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/security/oauth2-jwt#hash-and-verify-the-passwords](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/#hash-and-verify-the-passwords) or [tutorial/security/oauth2-jwt#install-pwdlib](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/#install-pwdlib)

> Create a PasswordHash instance with recommended settings
> The recommended algorithm is "Argon2".

### q022 · factual · easy

**Q:** Can anyone read what is inside a JWT that my API hands out?

**Expected:** Yes. A JWT is not encrypted, so anyone can recover its contents; it is signed, so you can verify that you issued it.

**Key facts:**
- JWTs are not encrypted
- they are signed so you can verify the issuer

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/security/oauth2-jwt#about-jwt](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/#about-jwt)

> It is not encrypted, so, anyone could recover the information from the contents.

### q023 · multi-section · medium

**Q:** When does the cleanup code after yield in a dependency run, and how can I make it run before the response goes out?

**Expected:** By default the code after yield runs after the response is sent. With Depends(scope="function") it runs when the path operation function returns, before the response is sent.

**Key facts:**
- by default exit code runs after the response
- scope="function" closes it before the response is sent

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/dependencies/dependencies-with-yield#a-database-dependency-with-yield](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/#a-database-dependency-with-yield)
2. [tutorial/dependencies/dependencies-with-yield#early-exit-and-scope](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/#early-exit-and-scope) or [advanced/advanced-dependencies#dependencies-with-yield-and-scope](https://fastapi.tiangolo.com/advanced/advanced-dependencies/#dependencies-with-yield-and-scope)

> The code following the `yield` statement is executed after the response:
> `Depends(scope="function")`

### q024 · factual · hard

**Q:** In a dependency with yield I catch an exception with except and do nothing else. What does the client see and why is this a problem?

**Expected:** The client still gets an HTTP 500, but FastAPI cannot notice the exception, so it is swallowed and not logged; you should re-raise it with raise (or raise a new HTTPException).

**Key facts:**
- the client gets a 500 Internal Server Error
- FastAPI cannot notice the swallowed exception
- re-raise the original exception

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/dependencies/dependencies-with-yield#dependencies-with-yield-and-except](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/#dependencies-with-yield-and-except) or [tutorial/dependencies/dependencies-with-yield#always-raise-in-dependencies-with-yield-and-except](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/#always-raise-in-dependencies-with-yield-and-except)

> FastAPI won't be able to notice there was an exception
> **you should re-raise the original exception**

### q025 · how-to · medium

**Q:** How can a dependency give every request the same HTTP client, opened when the app boots and closed when it stops?

**Expected:** Write a dependency that yields the client and use it with Depends(..., scope="lifespan"); FastAPI calls it once at startup, shares it across requests and runs the cleanup after yield at shutdown.

**Key facts:**
- use Depends with scope="lifespan"
- it is called once at startup and shared
- cleanup after yield runs at shutdown

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/dependencies/dependencies-with-yield#lifespan-dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/#lifespan-dependencies) or [advanced/lifespan#lifespan-dependencies](https://fastapi.tiangolo.com/advanced/lifespan/#lifespan-dependencies) or [advanced/lifespan#share-an-http-client-across-requests](https://fastapi.tiangolo.com/advanced/lifespan/#share-an-http-client-across-requests) or [advanced/lifespan#choose-what-runs-at-startup](https://fastapi.tiangolo.com/advanced/lifespan/#choose-what-runs-at-startup)

> FastAPI calls the dependency once at startup

### q026 · factual · easy

**Q:** For CORS purposes, are http://localhost and http://localhost:8080 considered the same origin?

**Expected:** No. An origin is the combination of protocol, domain and port, so a different port makes it a different origin.

**Key facts:**
- origin = protocol + domain + port
- a different port is a different origin

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/cors#origin](https://fastapi.tiangolo.com/tutorial/cors/#origin)

> An origin is the combination of protocol (`http`, `https`), domain

### q027 · factual · medium

**Q:** If I allow every origin with "*", will browser requests that carry cookies or an Authorization bearer header still work?

**Expected:** No. The wildcard only allows some kinds of communication and excludes anything with credentials (cookies, Authorization headers); list the allowed origins explicitly instead.

**Key facts:**
- the "*" wildcard excludes credentialed requests
- specify allowed origins explicitly

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/cors#wildcards](https://fastapi.tiangolo.com/tutorial/cors/#wildcards)

> excluding everything that involves credentials

### q028 · vague · medium

**Q:** my react frontend on localhost:3000 can't call my api, the browser console complains about something cross origin. how do I fix it?

**Expected:** Add CORSMiddleware to the app with a list of allowed origins that includes http://localhost:3000 (and allowed methods/headers/credentials as needed); different ports are different origins.

**Key facts:**
- use CORSMiddleware
- list the frontend origin in the allowed origins
- a different port is a different origin

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/cors#use-corsmiddleware](https://fastapi.tiangolo.com/tutorial/cors/#use-corsmiddleware) or [tutorial/cors#origin](https://fastapi.tiangolo.com/tutorial/cors/#origin)

> using the `CORSMiddleware`

### q029 · how-to · easy

**Q:** How do I send a confirmation email after replying to the client, without making the client wait for it?

**Expected:** Declare a BackgroundTasks parameter in the path operation and call background_tasks.add_task(send_email, ...); the task runs after the response is returned.

**Key facts:**
- declare a parameter of type BackgroundTasks
- use .add_task() with the function and its arguments
- it runs after the response

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/background-tasks#using-backgroundtasks](https://fastapi.tiangolo.com/tutorial/background-tasks/#using-backgroundtasks) or [tutorial/background-tasks#add-the-background-task](https://fastapi.tiangolo.com/tutorial/background-tasks/#add-the-background-task)

> with the method `.add_task()`

### q030 · factual · medium

**Q:** I need to run heavy number crunching that doesn't have to share memory with the API process. Is BackgroundTasks the right tool?

**Expected:** Probably not; for heavy computation that does not need the same process, a bigger tool like Celery with a job queue (RabbitMQ, Redis) is a better fit.

**Key facts:**
- BackgroundTasks runs in the same process
- use a tool like Celery for heavy work

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/background-tasks#caveat](https://fastapi.tiangolo.com/tutorial/background-tasks/#caveat)

> other bigger tools like [Celery](https://docs.celeryq.dev)

### q031 · factual · easy

**Q:** To accept file uploads, what extra package do I need and what do I import from fastapi?

**Expected:** Install python-multipart (uploads are sent as form data) and import File and UploadFile from fastapi.

**Key facts:**
- python-multipart must be installed
- import File and UploadFile

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/request-files#request-files](https://fastapi.tiangolo.com/tutorial/request-files/#request-files)
2. [tutorial/request-files#import-file](https://fastapi.tiangolo.com/tutorial/request-files/#import-file)

> first install [`python-multipart`]
> Import `File` and `UploadFile` from `fastapi`:

### q032 · factual · medium

**Q:** Why would I take an uploaded video as UploadFile instead of bytes?

**Expected:** UploadFile uses a spooled file: it stays in memory up to a size limit and then goes to disk, so large files don't consume all memory; it also exposes metadata like filename and content_type and needs no File() default.

**Key facts:**
- UploadFile uses a spooled temporary file
- large files are stored on disk instead of all in memory
- it exposes filename and content_type

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/request-files#file-parameters-with-uploadfile](https://fastapi.tiangolo.com/tutorial/request-files/#file-parameters-with-uploadfile)

> after passing this limit it will be stored on disk

### q033 · how-to · easy

**Q:** How can a client send several files in the same form field?

**Expected:** Declare the parameter as a list of bytes or of UploadFile; you receive a list.

**Key facts:**
- declare list[UploadFile] or list[bytes]

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/request-files#multiple-file-uploads](https://fastapi.tiangolo.com/tutorial/request-files/#multiple-file-uploads)

> declare a list of `bytes` or `UploadFile`

### q034 · how-to · easy

**Q:** How do I write pytest tests that call my API endpoints without running a server?

**Expected:** Install httpx, create a TestClient by passing it your app, and write test_ functions that use the client the same way as with httpx and assert on the responses; tests are normal def functions without await.

**Key facts:**
- use TestClient from Starlette/FastAPI
- it requires httpx
- test functions start with test_

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/testing#using-testclient](https://fastapi.tiangolo.com/tutorial/testing/#using-testclient)

> Create a `TestClient` by passing your **FastAPI** application to it.

### q035 · factual · easy

**Q:** I'm coming from Flask. What does FastAPI use in place of Blueprints to split routes across files?

**Expected:** APIRouter, which you can think of as a mini FastAPI class: it supports the same options (parameters, responses, dependencies, tags).

**Key facts:**
- APIRouter is the equivalent of Blueprints
- it supports the same options as FastAPI

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/bigger-applications#bigger-applications-multiple-files](https://fastapi.tiangolo.com/tutorial/bigger-applications/#bigger-applications-multiple-files) or [tutorial/bigger-applications#path-operations-with-apirouter](https://fastapi.tiangolo.com/tutorial/bigger-applications/#path-operations-with-apirouter)

> this would be the equivalent of Flask's Blueprints
> You can think of `APIRouter` as a "mini `FastAPI`" class.

### q036 · how-to · medium

**Q:** How can I serve the same set of routes under both /api/v1 and /api/latest?

**Expected:** Call include_router() more than once with the same router and a different prefix each time.

**Key facts:**
- include the same router several times
- use a different prefix each time

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/bigger-applications#include-the-same-router-multiple-times-with-different-prefix](https://fastapi.tiangolo.com/tutorial/bigger-applications/#include-the-same-router-multiple-times-with-different-prefix)

> multiple times with the *same* router using different prefixes

### q037 · multi-section · hard

**Q:** In a multi-file app, how do I give every endpoint of my items module the /items prefix, a tag and a token-check dependency without repeating them on each route? Can one route still add its own tag?

**Expected:** Pass prefix="/items", tags=["items"], dependencies=[Depends(get_token_header)] (and shared responses) to the APIRouter; they apply to all its path operations. A single path operation can still add extra tags and responses in its decorator. The prefix must not end with /.

**Key facts:**
- set prefix, tags and dependencies on the APIRouter
- they apply to every path operation of the router
- individual routes can add more tags and responses
- the prefix must not end with a slash

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/bigger-applications#another-module-with-apirouter](https://fastapi.tiangolo.com/tutorial/bigger-applications/#another-module-with-apirouter)
2. [tutorial/bigger-applications#add-some-custom-tags-responses-and-dependencies](https://fastapi.tiangolo.com/tutorial/bigger-applications/#add-some-custom-tags-responses-and-dependencies)

> we can add it to the `APIRouter`
> But we can still add _more_ `tags`

### q038 · factual · medium

**Q:** Why does the main module import the users and items submodules instead of importing each module's router variable directly?

**Expected:** Both submodules have a variable named router; importing them one after the other would make the second overwrite the first.

**Key facts:**
- both modules define a variable called router
- importing them directly would cause a name collision

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/bigger-applications#avoid-name-collisions](https://fastapi.tiangolo.com/tutorial/bigger-applications/#avoid-name-collisions)

> the `router` from `users` would overwrite the one from `items`

### q039 · how-to · easy

**Q:** My app object lives in app/main.py. How do I tell the fastapi command where it is so I don't have to pass the path every time?

**Expected:** Set the entrypoint in pyproject.toml under [tool.fastapi]: entrypoint = "app.main:app". Tools like the VS Code extension and FastAPI Cloud can also find it then.

**Key facts:**
- configure [tool.fastapi] entrypoint in pyproject.toml
- the value is app.main:app

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/bigger-applications#configure-the-entrypoint-in-pyproject-toml](https://fastapi.tiangolo.com/tutorial/bigger-applications/#configure-the-entrypoint-in-pyproject-toml) or [fastapi-cli#configure-the-app-entrypoint-in-pyproject-toml](https://fastapi.tiangolo.com/fastapi-cli/#configure-the-app-entrypoint-in-pyproject-toml)

> entrypoint = "app.main:app"

### q040 · factual · medium

**Q:** Should I still use @app.on_event("startup") and "shutdown" handlers?

**Expected:** No, they are deprecated; move setup and cleanup into one lifespan dependency (setup before yield, cleanup after). If a lifespan handler is passed to FastAPI(), the deprecated event handlers are skipped.

**Key facts:**
- on_event startup/shutdown are deprecated
- use a lifespan dependency with yield
- passing lifespan makes FastAPI skip event handlers

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/lifespan#alternative-events-deprecated](https://fastapi.tiangolo.com/advanced/lifespan/#alternative-events-deprecated)

> decorators are deprecated

### q041 · multi-section · hard

**Q:** If my app runs with 4 worker processes and shares an HTTP client through a lifespan dependency, how many clients exist? And does a mounted sub-application's lifespan run when the main app starts?

**Expected:** Each worker process has its own client, so 4. A mounted sub-application has its own lifespan, and starting the main application runs only the main application's lifespan.

**Key facts:**
- each worker has its own client
- mounted sub-applications have their own lifespan
- the main app start does not run the sub-app lifespan

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/lifespan#choose-what-runs-at-startup](https://fastapi.tiangolo.com/advanced/lifespan/#choose-what-runs-at-startup)
2. [advanced/lifespan#included-routers-and-mounted-applications](https://fastapi.tiangolo.com/advanced/lifespan/#included-routers-and-mounted-applications)

> each worker has its own client
> Starting the main application runs only the main application's lifespan.

### q042 · how-to · medium

**Q:** How do I create my database tables when the app boots, even though no endpoint needs anything back from that function?

**Expected:** Register it as an application dependency with lifespan scope: FastAPI(dependencies=[Depends(create_db_and_tables, scope="lifespan")]); the tables are created before requests are served.

**Key facts:**
- add it to FastAPI(dependencies=[...])
- use scope="lifespan"
- it runs before serving requests

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/lifespan#run-a-dependency-for-the-whole-application](https://fastapi.tiangolo.com/advanced/lifespan/#run-a-dependency-for-the-whole-application) or [tutorial/sql-databases#create-database-tables-on-startup](https://fastapi.tiangolo.com/tutorial/sql-databases/#create-database-tables-on-startup)

> app = FastAPI(dependencies=[Depends(create_db_and_tables, scope="lifespan")])

### q043 · factual · easy

**Q:** When I read a port number from an environment variable in Python, what type do I get?

**Expected:** Always a str; environment variables only hold text, so any conversion to another type has to be done in your code.

**Key facts:**
- environment variables are always strings

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/settings#types-and-validation](https://fastapi.tiangolo.com/advanced/settings/#types-and-validation)

> any value read in Python from an environment variable will be a `str`

### q044 · multi-section · medium

**Q:** How do I load configuration like an API key from a .env file into a typed settings object?

**Expected:** Install pydantic-settings, subclass BaseSettings with typed attributes, and set model_config with env_file=".env" so values are read from the file.

**Key facts:**
- install pydantic-settings
- subclass BaseSettings
- set env_file in model_config

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/settings#install-pydantic-settings](https://fastapi.tiangolo.com/advanced/settings/#install-pydantic-settings)
2. [advanced/settings#create-the-settings-object](https://fastapi.tiangolo.com/advanced/settings/#create-the-settings-object)
3. [advanced/settings#read-settings-from-env](https://fastapi.tiangolo.com/advanced/settings/#read-settings-from-env)

> Import `BaseSettings` from Pydantic and create a sub-class
> Here we define the config `env_file` inside of your Pydantic `Settings` class
> Add the `pydantic-settings` package to your project:

### q045 · factual · medium

**Q:** Why is the get_settings dependency decorated with lru_cache?

**Expected:** So the Settings object (and the .env file read) is created only once and reused, instead of reading the file from disk on every request.

**Key facts:**
- reading the file is slow
- lru_cache returns the same object after the first call

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/settings#creating-the-settings-only-once-with-lru-cache](https://fastapi.tiangolo.com/advanced/settings/#creating-the-settings-only-once-with-lru-cache)

> Reading a file from disk is normally a costly (slow) operation

### q046 · multi-section · medium

**Q:** How can my tests use different configuration values without touching real environment variables?

**Expected:** Provide settings through a dependency (get_settings) and, in tests, register a dependency override for it that returns a Settings object with the test values.

**Key facts:**
- provide settings via a dependency
- override that dependency in tests

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/settings#settings-in-a-dependency](https://fastapi.tiangolo.com/advanced/settings/#settings-in-a-dependency)
2. [advanced/settings#settings-and-testing](https://fastapi.tiangolo.com/advanced/settings/#settings-and-testing) or [advanced/testing-dependencies#use-the-app-dependency-overrides-attribute](https://fastapi.tiangolo.com/advanced/testing-dependencies/#use-the-app-dependency-overrides-attribute)

> it's very easy to override a dependency with your own custom settings
> creating a dependency override for `get_settings`

### q047 · vague · easy

**Q:** how do I do some stuff after the user already got their answer back?

**Expected:** Use background tasks: declare a BackgroundTasks parameter and add a function with add_task(); it runs after the response is returned.

**Key facts:**
- background tasks run after returning the response
- use BackgroundTasks.add_task

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [tutorial/background-tasks#background-tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/#background-tasks) or [tutorial/background-tasks#add-the-background-task](https://fastapi.tiangolo.com/tutorial/background-tasks/#add-the-background-task)

> You can define background tasks to be run *after* returning a response.

### q048 · unanswerable · easy

**Q:** How do I set up row-level security policies in Supabase?

**Expected:** I don't know based on the FastAPI docs.

*Notes:* off-topic: Supabase is not covered by the FastAPI docs

### q049 · unanswerable · medium

**Q:** Which TestClient option runs my test requests in parallel across several processes?

**Expected:** I don't know based on the FastAPI docs.

*Notes:* plausible: the docs describe no parallel option for TestClient

### q050 · unanswerable · easy

**Q:** What's the best way to train a sentiment classifier with scikit-learn?

**Expected:** I don't know based on the FastAPI docs.

*Notes:* off-topic: machine learning training is not covered

### q051 · factual · easy

**Q:** What status code does RedirectResponse send unless I choose another one?

**Expected:** 307 (Temporary Redirect).

**Key facts:**
- the default is 307 Temporary Redirect

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/custom-response#redirectresponse](https://fastapi.tiangolo.com/advanced/custom-response/#redirectresponse)

> Uses a 307 status code (Temporary Redirect) by default.

### q052 · how-to · easy

**Q:** How do I return an HTML page from an endpoint instead of JSON, with the docs showing it as text/html?

**Expected:** Import HTMLResponse and pass it as response_class in the path operation decorator; response_class also sets the media type documented in OpenAPI.

**Key facts:**
- use HTMLResponse
- pass it as response_class in the decorator
- response_class defines the media type

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/custom-response#html-response](https://fastapi.tiangolo.com/advanced/custom-response/#html-response)

> Pass `HTMLResponse` as the parameter `response_class` of your *path operation decorator*.

### q053 · multi-section · medium

**Q:** I want the fastest possible JSON output. Should I write a custom orjson response class?

**Expected:** No. For maximum performance use a response model (or return type) and don't declare a response_class; FastAPI then serializes directly with Pydantic, which is better than an orjson response.

**Key facts:**
- use a response model for maximum performance
- do not declare a response_class
- Pydantic serializes without intermediate steps

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/custom-response#json-performance](https://fastapi.tiangolo.com/advanced/custom-response/#json-performance)
2. [advanced/custom-response#orjson-or-response-model](https://fastapi.tiangolo.com/advanced/custom-response/#orjson-or-response-model)

> and don't declare a `response_class` in the *path operation decorator*
> than an `orjson` response

### q054 · how-to · medium

**Q:** How can I make every endpoint of an app return HTML unless told otherwise, instead of JSON?

**Expected:** Set default_response_class=HTMLResponse when creating the FastAPI app (or an APIRouter).

**Key facts:**
- use default_response_class
- it can be set on FastAPI or APIRouter

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/custom-response#default-response-class](https://fastapi.tiangolo.com/advanced/custom-response/#default-response-class)

> The parameter that defines this is `default_response_class`.

### q055 · factual · medium

**Q:** If my endpoint returns a JSONResponse object directly, is the data still filtered and converted through my response_model?

**Expected:** No. A Response returned directly (including JSONResponse) is not converted even if response_model is declared, and its media type is not documented automatically.

**Key facts:**
- returned Response objects bypass response_model conversion
- documentation is not generated automatically for them

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/custom-response#custom-response-html-stream-file-others](https://fastapi.tiangolo.com/advanced/custom-response/#custom-response-html-stream-file-others)

> the data won't be automatically converted (even if you declare a `response_model`)

### q056 · how-to · medium

**Q:** How do I make my app send anyone who comes in over plain http to https?

**Expected:** Add HTTPSRedirectMiddleware; requests to http or ws are redirected to the secure scheme (https or wss).

**Key facts:**
- use HTTPSRedirectMiddleware
- http and ws requests are redirected to https/wss

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/middleware#httpsredirectmiddleware](https://fastapi.tiangolo.com/advanced/middleware/#httpsredirectmiddleware)

> Any incoming request to `http` or `ws` will be redirected to the secure scheme instead.

### q057 · factual · medium

**Q:** What does TrustedHostMiddleware protect against, and can its allowed list contain wildcard domains?

**Expected:** It checks that requests have a correctly set Host header to guard against HTTP Host header attacks; allowed_hosts accepts wildcard domains like *.example.com.

**Key facts:**
- it guards against HTTP Host header attacks
- allowed_hosts supports wildcards like *.example.com

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/middleware#trustedhostmiddleware](https://fastapi.tiangolo.com/advanced/middleware/#trustedhostmiddleware)

> in order to guard against HTTP Host Header attacks
> Wildcard domains such as `*.example.com`

### q058 · vague · medium

**Q:** my api sends big json payloads and they're slow on phones. can fastapi squeeze them somehow?

**Expected:** Add GZipMiddleware: it compresses responses for requests whose Accept-Encoding includes gzip (standard and streaming), with minimum_size to skip small responses.

**Key facts:**
- use GZipMiddleware
- it applies when Accept-Encoding includes gzip
- minimum_size skips small responses

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/middleware#gzipmiddleware](https://fastapi.tiangolo.com/advanced/middleware/#gzipmiddleware)

> Handles GZip responses for any request that includes `"gzip"` in the `Accept-Encoding` header.

### q059 · how-to · medium

**Q:** In a WebSocket endpoint, how do I notice that the client closed the connection?

**Expected:** await websocket.receive_text() raises WebSocketDisconnect when the connection is closed; catch that exception and handle it (e.g. remove the client from your connection list).

**Key facts:**
- receive raises WebSocketDisconnect on close
- catch the exception to handle it

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/websockets#handling-disconnections-and-multiple-clients](https://fastapi.tiangolo.com/advanced/websockets/#handling-disconnections-and-multiple-clients)

> will raise a `WebSocketDisconnect` exception

### q060 · factual · medium

**Q:** Can a WebSocket endpoint use Depends, Query and Header like normal routes, and should it raise HTTPException on bad input?

**Expected:** Yes, Depends, Security, Cookie, Header, Path and Query work the same way. But raising HTTPException makes no sense there; raise a WebSocketException with a valid closing code instead.

**Key facts:**
- Depends, Query, Header, etc. work in WebSocket endpoints
- raise WebSocketException instead of HTTPException

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/websockets#using-depends-and-others](https://fastapi.tiangolo.com/advanced/websockets/#using-depends-and-others)

> They work the same way as for other FastAPI endpoints/*path operations*:
> instead we raise a `WebSocketException`

### q061 · multi-section · hard

**Q:** My app sits behind Nginx, which handles TLS. When users open /items they get redirected to http://localhost:8000/items/ instead of my public https URL. How do I fix it?

**Expected:** Start the server with --forwarded-allow-ips (the proxy's IP, or "*" if only the proxy can reach it) so it trusts the proxy's X-Forwarded-* headers; redirects then use the original public scheme and host.

**Key facts:**
- the proxy sends X-Forwarded-* headers
- enable trust with --forwarded-allow-ips
- redirects then use the public https URL

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/behind-a-proxy#enable-proxy-forwarded-headers](https://fastapi.tiangolo.com/advanced/behind-a-proxy/#enable-proxy-forwarded-headers) or [advanced/behind-a-proxy#how-proxy-forwarded-headers-work](https://fastapi.tiangolo.com/advanced/behind-a-proxy/#how-proxy-forwarded-headers-work) or [deployment/https#proxy-forwarded-headers](https://fastapi.tiangolo.com/deployment/https/#proxy-forwarded-headers)
2. [advanced/behind-a-proxy#redirects-with-https](https://fastapi.tiangolo.com/advanced/behind-a-proxy/#redirects-with-https)

> You can start FastAPI CLI with the *CLI Option* `--forwarded-allow-ips`
> it could redirect to `http://localhost:8000/items/`

### q062 · how-to · hard

**Q:** A proxy exposes my app under /api/v1 and removes that prefix before forwarding. What do I configure so the generated docs still work?

**Expected:** Run the server with --root-path /api/v1 (fastapi run --root-path); root_path is the ASGI mechanism that tells the app its public prefix, so the docs and OpenAPI use it.

**Key facts:**
- use the --root-path option
- root_path comes from the ASGI spec

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/behind-a-proxy#proxy-with-a-stripped-path-prefix](https://fastapi.tiangolo.com/advanced/behind-a-proxy/#proxy-with-a-stripped-path-prefix) or [advanced/behind-a-proxy#providing-the-root-path](https://fastapi.tiangolo.com/advanced/behind-a-proxy/#providing-the-root-path)

> you can configure the server with `fastapi run --root-path`

### q063 · how-to · medium

**Q:** In my tests I don't want to call the paid external auth provider my dependency uses. How do I swap it for a fake user?

**Expected:** Put an entry in app.dependency_overrides: the original dependency function as key and your fake function as value; reset it (e.g. to {}) after the tests.

**Key facts:**
- use app.dependency_overrides
- key is the original dependency, value is the override

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/testing-dependencies#use-the-app-dependency-overrides-attribute](https://fastapi.tiangolo.com/advanced/testing-dependencies/#use-the-app-dependency-overrides-attribute) or [advanced/testing-dependencies#use-cases-external-service](https://fastapi.tiangolo.com/advanced/testing-dependencies/#use-cases-external-service) or [advanced/settings#settings-and-testing](https://fastapi.tiangolo.com/advanced/settings/#settings-and-testing) or [advanced/testing-lifespan#test-with-a-fixed-github-response](https://fastapi.tiangolo.com/advanced/testing-lifespan/#test-with-a-fixed-github-response)

> your **FastAPI** application has an attribute `app.dependency_overrides`, it is a simple `dict`.

### q064 · multi-section · hard

**Q:** How can I allow 100 MB uploads on one endpoint while keeping a small body limit everywhere else, and do the URL and headers count toward that limit?

**Expected:** Set max_body_size (in bytes) when creating the FastAPI app and a different max_body_size on that single path operation (or on an APIRouter). The limit covers the whole request body, including all files and form fields, but not the URL or headers.

**Key facts:**
- max_body_size on the app sets the default
- a path operation can declare its own limit
- the whole body counts, URL and headers don't

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/request-body-limits#request-body-limits](https://fastapi.tiangolo.com/advanced/request-body-limits/#request-body-limits)
2. [advanced/request-body-limits#what-counts-toward-the-limit](https://fastapi.tiangolo.com/advanced/request-body-limits/#what-counts-toward-the-limit)

> You can set `max_body_size` in bytes when you create your `FastAPI` app.
> The URL and request headers are outside the body.

### q065 · multi-section · hard

**Q:** A client that posts JSON without any Content-Type header started failing. Why does FastAPI reject it, and how can I accept those requests again?

**Expected:** FastAPI only parses the body as JSON when Content-Type indicates JSON; this strict checking protects against CSRF for apps on localhost or internal networks. Setting strict_content_type=False parses bodies without Content-Type as JSON, like older versions.

**Key facts:**
- JSON is parsed only with a JSON Content-Type
- it protects against CSRF
- strict_content_type=False disables it

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/strict-content-type#strict-content-type-checking](https://fastapi.tiangolo.com/advanced/strict-content-type/#strict-content-type-checking)
2. [advanced/strict-content-type#csrf-risk](https://fastapi.tiangolo.com/advanced/strict-content-type/#csrf-risk)
3. [advanced/strict-content-type#allowing-requests-without-content-type](https://fastapi.tiangolo.com/advanced/strict-content-type/#allowing-requests-without-content-type)

> only when the `Content-Type` header indicates JSON
> **cross-site request forgery (CSRF)**
> `strict_content_type=False`

### q066 · how-to · medium

**Q:** My endpoint normally answers 200, but when it has to create the record I want 201, and I still want response_model filtering. How?

**Expected:** Declare a parameter of type Response in the path operation function, set response.status_code = 201 when you create the record, and return your data as usual; response_model still applies.

**Key facts:**
- declare a Response parameter
- set its status_code
- return data normally so response_model still filters it

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/response-change-status-code#use-a-response-parameter](https://fastapi.tiangolo.com/advanced/response-change-status-code/#use-a-response-parameter) or [advanced/response-change-status-code#use-case](https://fastapi.tiangolo.com/advanced/response-change-status-code/#use-case)

> You can declare a parameter of type `Response` in your *path operation function*

### q067 · factual · hard

**Q:** Why should HTTP Basic credentials be compared with secrets.compare_digest instead of ==?

**Expected:** == stops at the first different character, so response time leaks how much of the username/password was right (a timing attack); compare_digest takes the same time regardless.

**Key facts:**
- == returns early and leaks timing
- attackers can guess one character at a time
- compare_digest takes constant time

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/security/http-basic-auth#timing-attacks](https://fastapi.tiangolo.com/advanced/security/http-basic-auth/#timing-attacks) or [advanced/security/http-basic-auth#the-time-to-answer-helps-the-attackers](https://fastapi.tiangolo.com/advanced/security/http-basic-auth/#the-time-to-answer-helps-the-attackers) or [advanced/security/http-basic-auth#fix-it-with-secrets-compare-digest](https://fastapi.tiangolo.com/advanced/security/http-basic-auth/#fix-it-with-secrets-compare-digest) or [advanced/security/http-basic-auth#check-the-username](https://fastapi.tiangolo.com/advanced/security/http-basic-auth/#check-the-username)

> the attackers will know that they got _something_ right
> But in our code we are actually using `secrets.compare_digest()`.

### q068 · factual · easy

**Q:** What does an API protected with HTTP Basic Auth answer when the request carries no credentials?

**Expected:** A 401 Unauthorized error with a WWW-Authenticate header whose value is Basic (optionally with a realm), which makes the browser show a login prompt.

**Key facts:**
- status 401 Unauthorized
- WWW-Authenticate: Basic header

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/security/http-basic-auth#http-basic-auth](https://fastapi.tiangolo.com/advanced/security/http-basic-auth/#http-basic-auth)

> it returns an HTTP 401 "Unauthorized" error

### q069 · factual · medium

**Q:** After mounting a sub-application at /subapi, does the main app's /docs page list the sub-app's endpoints?

**Expected:** No. The main docs include only the main app's own path operations; the sub-application has its own docs at /subapi/docs.

**Key facts:**
- main docs show only its own path operations
- the sub-app has separate docs under its mount path

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/sub-applications#check-the-automatic-api-docs](https://fastapi.tiangolo.com/advanced/sub-applications/#check-the-automatic-api-docs)

> including only its own _path operations_

### q070 · vague · medium

**Q:** i want two totally separate apis in the same server, each one with its own swagger page

**Expected:** Create two FastAPI apps and mount one inside the other with app.mount("/subapi", subapi); each has its own OpenAPI schema and docs UI.

**Key facts:**
- mount a sub-application
- each app keeps its own OpenAPI and docs

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/sub-applications#sub-applications-mounts](https://fastapi.tiangolo.com/advanced/sub-applications/#sub-applications-mounts) or [advanced/sub-applications#mount-the-sub-application](https://fastapi.tiangolo.com/advanced/sub-applications/#mount-the-sub-application)

> with their own independent OpenAPI and their own docs UIs

### q071 · unanswerable · medium

**Q:** How do I configure FastAPI's built-in rate limiter to allow 100 requests per minute per IP?

**Expected:** I don't know based on the FastAPI docs.

*Notes:* plausible: FastAPI has no built-in rate limiter in the docs

### q072 · unanswerable · easy

**Q:** How do I center a div with CSS grid?

**Expected:** I don't know based on the FastAPI docs.

*Notes:* off-topic: CSS layout

### q073 · unanswerable · medium

**Q:** Which FastAPI middleware automatically retries requests that failed with a 5xx error?

**Expected:** I don't know based on the FastAPI docs.

*Notes:* plausible: no retry middleware exists in the docs

### q074 · unanswerable · easy

**Q:** How do I write a stored procedure in PostgreSQL?

**Expected:** I don't know based on the FastAPI docs.

*Notes:* off-topic: PostgreSQL programming

### q075 · vague · medium

**Q:** i need to send a huge generated csv to the client bit by bit instead of building it all in memory first

**Expected:** Use StreamingResponse with a generator (sync or async) that yields the chunks; the body is streamed as it is produced.

**Key facts:**
- use StreamingResponse
- pass a generator or async generator that yields chunks

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [advanced/custom-response#streamingresponse](https://fastapi.tiangolo.com/advanced/custom-response/#streamingresponse)

> Takes an async generator or a normal generator/iterator (a function with `yield`) and streams the response body.

### q076 · factual · medium

**Q:** When deploying to a Kubernetes cluster, should each container run several Uvicorn worker processes?

**Expected:** Usually not: run a single Uvicorn process per container and handle replication at the cluster level with more containers behind the load balancer.

**Key facts:**
- one process per container
- replication is handled by the cluster

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [deployment/docker#one-process-per-container](https://fastapi.tiangolo.com/deployment/docker/#one-process-per-container)

> you probably would want to have **a single (Uvicorn) process per container**

### q077 · factual · easy

**Q:** Should I build my image on top of tiangolo/uvicorn-gunicorn-fastapi?

**Expected:** No. That official FastAPI base image is deprecated; build your own image from the official Python image instead.

**Key facts:**
- the tiangolo/uvicorn-gunicorn-fastapi image is deprecated
- build from the official Python image

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [deployment/docker#base-docker-image](https://fastapi.tiangolo.com/deployment/docker/#base-docker-image)

> But it is now deprecated.

### q078 · factual · hard

**Q:** Why does the example Dockerfile copy the requirements file on its own before copying the app code?

**Expected:** Docker builds images in cached layers; copying only the dependency file first lets the slow dependency-install layer be reused when only the code changes, making rebuilds much faster.

**Key facts:**
- Docker builds images in cached layers
- dependencies change less often than code
- the install step is reused from cache

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [deployment/docker#docker-cache](https://fastapi.tiangolo.com/deployment/docker/#docker-cache)

> we first copy the **file with the dependencies alone**, not the rest of the code

### q079 · vague · hard

**Q:** when I stop my docker container the shutdown cleanup of my app never seems to run and stopping takes like 10 seconds

**Expected:** Write CMD in exec form, CMD ["fastapi", "run", "app/main.py", "--port", "80"], not shell form; the exec form lets FastAPI shut down gracefully and run the cleanup in lifespan dependencies.

**Key facts:**
- use the exec form of CMD
- shell form prevents graceful shutdown
- exec form runs lifespan cleanup

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [deployment/docker#use-cmd-exec-form](https://fastapi.tiangolo.com/deployment/docker/#use-cmd-exec-form)

> Use the **exec** form so FastAPI can shut down gracefully

### q080 · multi-section · medium

**Q:** My API loads a 1 GB machine learning model into memory. If I run it with 4 worker processes, about how much RAM will it use and why?

**Expected:** About 4 GB: each worker process loads its own copy of the model, because separate processes normally don't share memory.

**Key facts:**
- processes don't share memory
- each worker loads its own copy
- 4 workers x 1 GB = about 4 GB

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [deployment/concepts#memory-per-process](https://fastapi.tiangolo.com/deployment/concepts/#memory-per-process)
2. [deployment/concepts#server-memory](https://fastapi.tiangolo.com/deployment/concepts/#server-memory)

> multiple processes normally **don't share any memory**
> each will consume 1 GB of RAM

### q081 · multi-section · medium

**Q:** My app runs as several replicas. Where should database migrations run so they don't execute multiple times?

**Expected:** Run them only once, before starting the app: with several containers (e.g. in Kubernetes), use a separate container that runs the previous steps in a single process; with a single container, run them in it right before starting the server.

**Key facts:**
- migrations should run only once
- use a separate container/init container for multiple replicas
- a single container can run them before starting

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [deployment/concepts#previous-steps-before-starting](https://fastapi.tiangolo.com/deployment/concepts/#previous-steps-before-starting)
2. [deployment/docker#multiple-containers](https://fastapi.tiangolo.com/deployment/docker/#multiple-containers) or [deployment/docker#single-container](https://fastapi.tiangolo.com/deployment/docker/#single-container) or [deployment/concepts#examples-of-previous-steps-strategies](https://fastapi.tiangolo.com/deployment/concepts/#examples-of-previous-steps-strategies)

> you might want to run **database migrations**
> you would probably want to have a **separate container** doing the work of the **previous steps**

### q082 · vague · medium

**Q:** what happens to my whole api if some endpoint has a bug and throws

**Expected:** FastAPI contains the error to the request that triggered it: that client gets a 500 Internal Server Error and the app keeps serving other requests. Only crashes of the whole process need an external tool to restart it.

**Key facts:**
- the error is contained to that request
- that client gets a 500
- full crashes need an external restart tool

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [deployment/concepts#small-errors-automatically-handled](https://fastapi.tiangolo.com/deployment/concepts/#small-errors-automatically-handled) or [deployment/concepts#restart-after-crash](https://fastapi.tiangolo.com/deployment/concepts/#restart-after-crash)

> FastAPI will normally contain it to the single request that triggered the error

### q083 · how-to · easy

**Q:** My server has 4 CPU cores. How do I make my app actually use all of them?

**Expected:** Run several worker processes with the --workers option, e.g. fastapi run --workers 4 main.py (or uvicorn ... --workers 4).

**Key facts:**
- use the --workers option
- works with fastapi run or uvicorn

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [deployment/server-workers#multiple-workers](https://fastapi.tiangolo.com/deployment/server-workers/#multiple-workers) or [deployment/docker#containers-with-multiple-processes-and-special-cases](https://fastapi.tiangolo.com/deployment/docker/#containers-with-multiple-processes-and-special-cases) or [deployment/server-workers#recap](https://fastapi.tiangolo.com/deployment/server-workers/#recap)

> You can start multiple workers with the `--workers` command line option:

### q084 · factual · medium

**Q:** Which TLS termination proxies renew HTTPS certificates automatically on their own?

**Expected:** Traefik and Caddy handle renewals automatically; Nginx needs an external component like Certbot.

**Key facts:**
- Traefik renews automatically
- Caddy renews automatically
- Nginx needs Certbot

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [deployment/concepts#example-tools-for-https](https://fastapi.tiangolo.com/deployment/concepts/#example-tools-for-https)

> Automatically handles certificate renewals

### q085 · factual · easy

**Q:** Roughly how long does a Let's Encrypt certificate stay valid before it has to be renewed?

**Expected:** About 3 months.

**Key facts:**
- certificates expire about 3 months after being acquired

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [deployment/https#certificate-renewal](https://fastapi.tiangolo.com/deployment/https/#certificate-renewal)

> about 3 months after acquiring it

### q086 · multi-section · medium

**Q:** How should I pin fastapi, starlette and pydantic in my project's requirements?

**Expected:** Pin fastapi to the version you know works (e.g. fastapi[standard]==0.112.0 or >=0.112.0,<0.113.0); don't pin starlette, let FastAPI choose it; pin pydantic to any version above 1.0.0 that works for you.

**Key facts:**
- pin the fastapi version
- do not pin starlette
- pydantic can be any working version above 1.0.0

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [deployment/versions#pin-your-fastapi-version](https://fastapi.tiangolo.com/deployment/versions/#pin-your-fastapi-version)
2. [deployment/versions#about-starlette](https://fastapi.tiangolo.com/deployment/versions/#about-starlette)
3. [deployment/versions#about-pydantic](https://fastapi.tiangolo.com/deployment/versions/#about-pydantic)

> that would mean that you would use exactly the version `0.112.0`.
> You shouldn't pin the version of `starlette`.
> You can pin Pydantic to any version above `1.0.0` that works for you.

### q087 · factual · medium

**Q:** Can going from FastAPI 0.112.0 to 0.112.1 break my code?

**Expected:** It shouldn't: PATCH changes (the last number) are only for bug fixes and non-breaking changes. Below 1.0.0, MINOR version changes can include breaking changes.

**Key facts:**
- PATCH releases are non-breaking
- below 1.0.0 MINOR releases may break

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [deployment/versions#about-versions](https://fastapi.tiangolo.com/deployment/versions/#about-versions)

> any "PATCH" version change is for bug fixes and non-breaking changes
> Breaking changes and new features are added in "MINOR" versions.

### q088 · factual · easy

**Q:** Is hiding the /docs page in production a good way to secure my API?

**Expected:** No. It adds no security: the path operations are still available; protect them with proper security instead.

**Key facts:**
- hiding docs does not add security
- endpoints remain reachable

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [how-to/conditional-openapi#about-security-apis-and-docs](https://fastapi.tiangolo.com/how-to/conditional-openapi/#about-security-apis-and-docs)

> *shouldn't* be the way to protect your API

### q089 · how-to · medium

**Q:** How can I switch off the OpenAPI schema and all the docs pages in one environment just through an environment variable?

**Expected:** Read openapi_url from Pydantic settings (default "/openapi.json") and pass it to FastAPI(openapi_url=...); setting OPENAPI_URL to an empty string disables the schema and the docs UIs, which then return 404.

**Key facts:**
- make openapi_url a setting
- set OPENAPI_URL to an empty string to disable
- /openapi.json, /docs and /redoc return 404

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [how-to/conditional-openapi#conditional-openapi-from-settings-and-env-vars](https://fastapi.tiangolo.com/how-to/conditional-openapi/#conditional-openapi-from-settings-and-env-vars)

> by setting the environment variable `OPENAPI_URL` to the empty string

### q090 · how-to · easy

**Q:** How do I turn off syntax highlighting in the Swagger docs page?

**Expected:** Pass swagger_ui_parameters={"syntaxHighlight": False} when creating the FastAPI app.

**Key facts:**
- use swagger_ui_parameters
- set syntaxHighlight to False

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [how-to/configure-swagger-ui#configure-swagger-ui](https://fastapi.tiangolo.com/how-to/configure-swagger-ui/#configure-swagger-ui) or [how-to/configure-swagger-ui#disable-syntax-highlighting](https://fastapi.tiangolo.com/how-to/configure-swagger-ui/#disable-syntax-highlighting)

> pass the `swagger_ui_parameters` argument
> setting `syntaxHighlight` to `False`

### q091 · multi-section · hard

**Q:** I want ReDoc to show a custom logo, which needs a change in the generated OpenAPI schema. How do I do it without rebuilding the schema on every docs request?

**Expected:** Write a custom_openapi() function that uses get_openapi() to generate the schema, add info["x-logo"], store the result in app.openapi_schema and return the cached one if it exists, then replace app.openapi with that function.

**Key facts:**
- generate the schema with the same utility (get_openapi)
- add x-logo to the info object
- cache it in app.openapi_schema
- replace the app's .openapi() method

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [how-to/extending-openapi#generate-the-openapi-schema](https://fastapi.tiangolo.com/how-to/extending-openapi/#generate-the-openapi-schema) or [how-to/extending-openapi#overriding-the-defaults](https://fastapi.tiangolo.com/how-to/extending-openapi/#overriding-the-defaults)
2. [how-to/extending-openapi#modify-the-openapi-schema](https://fastapi.tiangolo.com/how-to/extending-openapi/#modify-the-openapi-schema)
3. [how-to/extending-openapi#cache-the-openapi-schema](https://fastapi.tiangolo.com/how-to/extending-openapi/#cache-the-openapi-schema)
4. [how-to/extending-openapi#override-the-method](https://fastapi.tiangolo.com/how-to/extending-openapi/#override-the-method)

> use the same utility function to generate the OpenAPI schema, inside a `custom_openapi()` function
> adding a custom `x-logo` to the `info` "object" in the OpenAPI schema
> You can use the property `.openapi_schema` as a "cache"
> Now you can replace the `.openapi()` method with your new function.

### q092 · factual · medium

**Q:** If I write my endpoint with plain def instead of async def, will a slow blocking call in it freeze the whole server?

**Expected:** No. A path operation function declared with normal def is run in an external threadpool that is then awaited, so it doesn't block the server.

**Key facts:**
- def path operations run in a threadpool
- they don't block the server

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [async#path-operation-functions](https://fastapi.tiangolo.com/async/#path-operation-functions)

> it is run in an external threadpool that is then awaited

### q093 · vague · easy

**Q:** the library I'm using says to call it with await. what do I need to change in my endpoint?

**Expected:** Declare the path operation function with async def and await the library call inside it; await only works inside async def functions.

**Key facts:**
- declare the path operation with async def
- await only works inside async def

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [async#in-a-hurry](https://fastapi.tiangolo.com/async/#in-a-hurry)

> declare your *path operation functions* with `async def`

### q094 · multi-section · medium

**Q:** What's the difference between running my app with fastapi dev and with fastapi run?

**Expected:** fastapi dev is development mode: auto-reload on, listening on 127.0.0.1 only, and it sets FASTAPI_ENV to development. fastapi run is production mode: auto-reload off and listening on 0.0.0.0 (all addresses).

**Key facts:**
- dev enables auto-reload, run disables it
- dev listens on 127.0.0.1, run on 0.0.0.0
- dev is for development, run for production

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [fastapi-cli#fastapi-dev](https://fastapi.tiangolo.com/fastapi-cli/#fastapi-dev)
2. [fastapi-cli#fastapi-run](https://fastapi.tiangolo.com/fastapi-cli/#fastapi-run)

> Running `fastapi dev` initiates development mode.
> Executing `fastapi run` starts FastAPI in production mode.

### q095 · vague · hard

**Q:** my container runs behind traefik with https, but the app thinks it's plain http and the urls it builds are wrong

**Expected:** Add --proxy-headers to the fastapi run command in the container so Uvicorn trusts the proxy's headers saying the app runs behind HTTPS.

**Key facts:**
- add the --proxy-headers option
- it trusts the TLS termination proxy's headers

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [deployment/docker#behind-a-tls-termination-proxy](https://fastapi.tiangolo.com/deployment/docker/#behind-a-tls-termination-proxy) or [advanced/behind-a-proxy#redirects-with-https](https://fastapi.tiangolo.com/advanced/behind-a-proxy/#redirects-with-https)

> add the option `--proxy-headers`

### q096 · unanswerable · easy

**Q:** How do I build an Android screen with Kotlin and Jetpack Compose?

**Expected:** I don't know based on the FastAPI docs.

*Notes:* off-topic: mobile development

### q097 · unanswerable · easy

**Q:** How do I configure a Kafka consumer group in Java?

**Expected:** I don't know based on the FastAPI docs.

*Notes:* off-topic: Kafka and Java

### q098 · unanswerable · medium

**Q:** What is the default timeout after which FastAPI cancels a slow path operation?

**Expected:** I don't know based on the FastAPI docs.

*Notes:* plausible: the docs define no request timeout

### q099 · unanswerable · medium

**Q:** Which FastAPI decorator caches a GET endpoint's response for a given number of seconds?

**Expected:** I don't know based on the FastAPI docs.

*Notes:* plausible: the docs describe no response-caching decorator

### q100 · multi-section · hard

**Q:** My endpoints run CPU-heavy model inference. Should they be async def, and how do I make use of several CPU cores?

**Expected:** CPU-bound work like inference benefits from parallelism (multiple processes) rather than from async concurrency, which helps when there is a lot of waiting. To use several cores, run multiple worker processes with --workers.

**Key facts:**
- CPU-bound work benefits from parallelism/multiprocessing
- use multiple worker processes with --workers

**Gold** (every numbered requirement must be retrieved; alternatives joined by *or*):
1. [async#concurrency-parallelism-web-machine-learning](https://fastapi.tiangolo.com/async/#concurrency-parallelism-web-machine-learning)
2. [deployment/server-workers#multiple-workers](https://fastapi.tiangolo.com/deployment/server-workers/#multiple-workers) or [deployment/docker#containers-with-multiple-processes-and-special-cases](https://fastapi.tiangolo.com/deployment/docker/#containers-with-multiple-processes-and-special-cases) or [deployment/server-workers#recap](https://fastapi.tiangolo.com/deployment/server-workers/#recap)

> exploit the benefits of parallelism and multiprocessing
> You can start multiple workers with the `--workers` command line option:
