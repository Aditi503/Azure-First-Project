"""
Routes and views for the flask application.
"""

from datetime import datetime
from flask import render_template, flash, redirect, request, session, url_for
# from werkzeug.urls import url_parse
from urllib.parse import urlparse
from config import Config
from FlaskWebProject import app, db
from FlaskWebProject.forms import LoginForm, PostForm
from flask_login import current_user, login_user, logout_user, login_required
from FlaskWebProject.models import User, Post
import msal
import uuid
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

imageSourceUrl = 'https://'+ app.config['BLOB_ACCOUNT']  + '.blob.core.windows.net/' + app.config['BLOB_CONTAINER']  + '/'

@app.route('/')
@app.route('/home')
@login_required
def home():
    user = User.query.filter_by(username=current_user.username).first_or_404()
    posts = Post.query.all()
    return render_template(
        'index.html',
        title='Home Page',
        posts=posts
    )

@app.route('/new_post', methods=['GET', 'POST'])
@login_required
def new_post():
    form = PostForm(request.form)
    if form.validate_on_submit():
        post = Post()
        post.save_changes(form, request.files['image_path'], current_user.id, new=True)
        return redirect(url_for('home'))
    return render_template(
        'post.html',
        title='Create Post',
        imageSource=imageSourceUrl,
        form=form
    )

@app.route('/post/<int:id>', methods=['GET', 'POST'])
@login_required
def post(id):
    post = Post.query.get(int(id))
    form = PostForm(formdata=request.form, obj=post)
    if form.validate_on_submit():
        post.save_changes(form, request.files['image_path'], current_user.id)
        return redirect(url_for('home'))
    return render_template(
        'post.html',
        title='Edit Post',
        imageSource=imageSourceUrl,
        form=form
    )

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            logger.warning("Invalid login attempt")
            flash('Invalid username or password')
            return redirect(url_for('login'))
        login_user(user, remember=form.remember_me.data)

        next_page = request.args.get('next')
        if next_page and not urlparse(next_page).netloc:
            return redirect(next_page)

    # A unique state value is generated and stored in session.
    # This helps protect against CSRF attacks during OAuth login.
    session["state"] = str(uuid.uuid4())

    # This builds the Microsoft login URL that the user will be redirected to.
    # It includes requested scopes and the generated state value.
    auth_url = _build_auth_url(scopes=Config.SCOPE, state=session["state"])

    return render_template('login.html', title='Sign In', form=form, auth_url=auth_url)

@app.route(Config.REDIRECT_PATH)  # Its absolute URL must match your app's redirect_uri set in AAD
def authorized():
    # The returned state must match the one stored in session.
    # If it does not match, the request is ignored for security reasons.
    if request.args.get('state') != session.get("state"):
        return redirect(url_for("home"))

    # If Microsoft sends an error response, it means authentication failed.
    if "error" in request.args:
        return render_template("auth_error.html", result=request.args)

    if request.args.get('code'):
        cache = _load_cache()

        # TODO: Acquire a token from a built msal app, along with the appropriate redirect URI
        # This exchanges the authorization code received from Microsoft
        # for an access token and ID token using MSAL.
        result = _build_msal_app(cache=cache).acquire_token_by_authorization_code(
            request.args['code'],
            scopes=Config.SCOPE,
            redirect_uri=url_for('authorized', _external=True, _scheme='https')
        )

        # If token acquisition fails, show the error details to the user.
        if "error" in result:
            return render_template("auth_error.html", result=result)

        # Store the authenticated Microsoft user details in session.
        session["user"] = result.get("id_token_claims")

        # In a real-world application, user mapping would be done dynamically.
        # For simplicity, all Microsoft-authenticated users are mapped to admin.
        user = User.query.filter_by(username="admin").first()
        login_user(user)
        logger.info("Admin logged in successfully")

        # Save the token cache back into session if it was updated.
        _save_cache(cache)

    return redirect(url_for('home'))

@app.route('/logout')
def logout():
    logout_user()
    logger.info("User logged out")

    if session.get("user"):  # Used MS Login
        # Clears all session data including tokens and user details.
        session.clear()

        # Redirects the user to Microsoft's logout endpoint
        # so the Azure session is also terminated.
        return redirect(
            Config.AUTHORITY + "/oauth2/v2.0/logout" +
            "?post_logout_redirect_uri=" + url_for("login", _external=True)
        )

    return redirect(url_for('login'))

def _load_cache():
    # TODO: Load the cache from `msal`, if it exists
    # This function initializes MSAL's token cache.
    # If a token cache is already stored in the session,
    # it is deserialized and reused to avoid re-authentication.
    cache = msal.SerializableTokenCache()
    if session.get("token_cache"):
        cache.deserialize(session["token_cache"])
    return cache

def _save_cache(cache):
    # TODO: Save the cache, if it has changed
    # MSAL updates the cache internally when tokens are added or refreshed.
    # This condition ensures the cache is saved only when changes occur.
    if cache.has_state_changed:
        session["token_cache"] = cache.serialize()

def _build_msal_app(cache=None, authority=None):
    # TODO: Return a ConfidentialClientApplication
    # This creates an MSAL client configured with:
    # - Application Client ID
    # - Azure AD authority
    # - Client Secret for secure authentication
    # - Token cache for session reuse
    return msal.ConfidentialClientApplication(
        Config.CLIENT_ID,
        authority=authority or Config.AUTHORITY,
        client_credential=Config.CLIENT_SECRET,
        token_cache=cache
    )

def _build_auth_url(authority=None, scopes=None, state=None):
    # TODO: Return the full Auth Request URL with appropriate Redirect URI
    # This generates the Microsoft login URL that the user is redirected to.
    # It includes required scopes, state for security,
    # and a redirect URI that Azure AD will call after login.
    return _build_msal_app(authority=authority).get_authorization_request_url(
        scopes or [],
        state=state or str(uuid.uuid4()),
        redirect_uri=url_for('authorized', _external=True, _scheme='https')
    )
