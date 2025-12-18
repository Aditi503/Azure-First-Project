from os import environ
from FlaskWebProject import app

if __name__ == '__main__':
    HOST = environ.get('SERVER_HOST', 'localhost')
    PORT = int(environ.get('SERVER_PORT', 5555))

    # app.run(
    #     host=HOST,
    #     port=PORT,
    #     debug=True
    # )


app.run(HOST, PORT, ssl_context='adhoc')