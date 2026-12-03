"""
Baaz Ki Nazar — Login Page

Streamlit login interface for user authentication.
"""

import streamlit as st
from backend.services.auth_service import AuthService, UserRepository


def render_login():
    """Render the login page."""
    st.set_page_config(
        page_title="Baaz Ki Nazar - Login",
        page_icon="🦅",
        layout="centered",
        initial_sidebar_state="collapsed",
    )

    # Custom styling for login page
    st.markdown(
        """
        <style>
        .login-container {
            max-width: 400px;
            margin: 0 auto;
        }
        .login-title {
            text-align: center;
            color: #e8eaed;
            margin-bottom: 2rem;
        }
        [data-testid="stApp"] {
            background: linear-gradient(135deg, #0f1419 0%, #1a2332 100%);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<h1 class='login-title'>🦅 Baaz Ki Nazar</h1>", unsafe_allow_html=True)
        st.markdown("<h3 class='login-title'>Industrial Safety Monitoring</h3>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login_form"):
            username = st.text_input(
                "Username",
                placeholder="Enter your username",
                key="login_username"
            )
            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password",
                key="login_password"
            )

            col1, col2 = st.columns(2)
            with col1:
                login_button = st.form_submit_button("🔓 Login", use_container_width=True)
            with col2:
                signup_button = st.form_submit_button("📝 Sign Up", use_container_width=True)

        if login_button:
            if username and password:
                _handle_login(username, password)
            else:
                st.error("Please enter both username and password")

        if signup_button:
            st.session_state.show_signup = True
            st.rerun()

    # Show signup form if requested
    if st.session_state.get("show_signup", False):
        st.divider()
        _render_signup_form()


def _handle_login(username: str, password: str):
    """Handle login attempt."""
    repo = UserRepository()
    user = repo.get_user_by_username(username)

    if user and AuthService.verify_password(password, user.password_hash):
        if not user.is_active:
            st.error("This account has been deactivated. Contact your administrator.")
            return

        # Update last login
        repo.update_last_login(user.id)

        # Set session state
        st.session_state.authenticated = True
        st.session_state.user_id = user.id
        st.session_state.username = user.username
        st.session_state.role = user.role
        st.session_state.email = user.email

        st.success(f"Welcome, {username}! 👋")
        st.rerun()
    else:
        st.error("Invalid username or password")


def _render_signup_form():
    """Render the signup form."""
    st.subheader("Create New Account")

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("signup_form"):
            new_username = st.text_input(
                "Username",
                placeholder="Choose a username",
                key="signup_username"
            )
            new_email = st.text_input(
                "Email",
                placeholder="Enter your email",
                key="signup_email"
            )
            new_password = st.text_input(
                "Password",
                type="password",
                placeholder="Create a password",
                key="signup_password"
            )
            new_password_confirm = st.text_input(
                "Confirm Password",
                type="password",
                placeholder="Confirm your password",
                key="signup_password_confirm"
            )

            st.info(
                "Password requirements:\n"
                "• At least 8 characters\n"
                "• One uppercase letter\n"
                "• One lowercase letter\n"
                "• One digit"
            )

            col1, col2 = st.columns(2)
            with col1:
                submit_button = st.form_submit_button("✓ Create Account", use_container_width=True)
            with col2:
                cancel_button = st.form_submit_button("✗ Cancel", use_container_width=True)

            if submit_button:
                _handle_signup(new_username, new_email, new_password, new_password_confirm)

            if cancel_button:
                st.session_state.show_signup = False
                st.rerun()


def _handle_signup(username: str, email: str, password: str, password_confirm: str):
    """Handle signup attempt."""
    # Validation
    if not username or not email or not password:
        st.error("Please fill in all fields")
        return

    if password != password_confirm:
        st.error("Passwords do not match")
        return

    is_valid, message = AuthService.validate_password_strength(password)
    if not is_valid:
        st.error(f"Password too weak: {message}")
        return

    # Check if user already exists
    repo = UserRepository()
    if repo.user_exists(username):
        st.error(f"Username '{username}' is already taken")
        return

    try:
        # Create new user (default role is operator)
        new_user = AuthService.create_user(username, email, password, role="operator")
        repo.save_user(new_user)

        st.success("Account created successfully! You can now log in.")
        st.session_state.show_signup = False
        st.rerun()

    except Exception as e:
        st.error(f"Error creating account: {str(e)}")


def check_authentication():
    """Check if user is authenticated. Redirect to login if not."""
    if not st.session_state.get("authenticated", False):
        st.switch_page("app.py")
