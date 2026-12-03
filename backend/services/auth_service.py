"""
Baaz Ki Nazar — Authentication Service

Handles user authentication, password hashing, and user management.
"""

import hashlib
import secrets
from datetime import datetime
from typing import Optional, Tuple
from database.models import User


class AuthService:
    """Service for user authentication and password management."""

    @staticmethod
    def hash_password(password: str, salt: Optional[str] = None) -> Tuple[str, str]:
        """
        Hash a password using PBKDF2 with SHA256.
        
        Args:
            password: Plain text password
            salt: Optional salt (generated if not provided)
            
        Returns:
            Tuple of (hashed_password, salt)
        """
        if salt is None:
            salt = secrets.token_hex(32)
        
        # Use PBKDF2 with 100,000 iterations
        hashed = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000
        )
        
        return f"{hashed.hex()}${salt}", salt

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """
        Verify a password against its hash.
        
        Args:
            password: Plain text password to verify
            password_hash: Stored hash (format: hash$salt)
            
        Returns:
            True if password is correct, False otherwise
        """
        try:
            stored_hash, salt = password_hash.split('$')
            hashed, _ = AuthService.hash_password(password, salt)
            return hashed == password_hash
        except (ValueError, AttributeError):
            return False

    @staticmethod
    def create_user(
        username: str,
        email: str,
        password: str,
        role: str = "operator"
    ) -> User:
        """
        Create a new user with hashed password.
        
        Args:
            username: Username
            email: Email address
            password: Plain text password
            role: User role (operator or maintainer)
            
        Returns:
            User object with hashed password
        """
        if role not in ["operator", "maintainer"]:
            raise ValueError(f"Invalid role: {role}")
        
        password_hash, _ = AuthService.hash_password(password)
        
        user = User(
            username=username,
            email=email,
            password_hash=password_hash,
            role=role,
            is_active=True
        )
        return user

    @staticmethod
    def validate_password_strength(password: str) -> Tuple[bool, str]:
        """
        Validate password strength.
        
        Args:
            password: Password to validate
            
        Returns:
            Tuple of (is_valid, message)
        """
        if len(password) < 8:
            return False, "Password must be at least 8 characters long"
        
        if not any(c.isupper() for c in password):
            return False, "Password must contain at least one uppercase letter"
        
        if not any(c.islower() for c in password):
            return False, "Password must contain at least one lowercase letter"
        
        if not any(c.isdigit() for c in password):
            return False, "Password must contain at least one digit"
        
        return True, "Password is strong"


class UserRepository:
    """Repository for user database operations."""

    def __init__(self, db=None):
        """Initialize with optional database connection."""
        from database.connection import get_database
        self.db = db or get_database()

    def create_table(self):
        """Create users table if it doesn't exist."""
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'operator',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                last_login TEXT
            )
        """)
        self.db.commit()

    def save_user(self, user: User) -> bool:
        """Save a user to the database."""
        try:
            self.db.execute("""
                INSERT OR REPLACE INTO users 
                (id, username, email, password_hash, role, is_active, created_at, last_login)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user.id,
                user.username,
                user.email,
                user.password_hash,
                user.role,
                1 if user.is_active else 0,
                user.created_at,
                user.last_login
            ))
            self.db.commit()
            return True
        except Exception as e:
            print(f"Error saving user: {e}")
            return False

    def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        try:
            cursor = self.db.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)
            )
            row = cursor.fetchone()
            if row:
                return self._row_to_user(row)
            return None
        except Exception as e:
            print(f"Error fetching user: {e}")
            return None

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        try:
            cursor = self.db.execute(
                "SELECT * FROM users WHERE id = ?",
                (user_id,)
            )
            row = cursor.fetchone()
            if row:
                return self._row_to_user(row)
            return None
        except Exception as e:
            print(f"Error fetching user: {e}")
            return None

    def get_all_users(self) -> list:
        """Get all users."""
        try:
            cursor = self.db.execute("SELECT * FROM users ORDER BY created_at DESC")
            rows = cursor.fetchall()
            return [self._row_to_user(row) for row in rows]
        except Exception as e:
            print(f"Error fetching users: {e}")
            return []

    def update_last_login(self, user_id: str) -> bool:
        """Update user's last login timestamp."""
        try:
            self.db.execute(
                "UPDATE users SET last_login = ? WHERE id = ?",
                (datetime.now().isoformat(), user_id)
            )
            self.db.commit()
            return True
        except Exception as e:
            print(f"Error updating last login: {e}")
            return False

    def delete_user(self, user_id: str) -> bool:
        """Delete a user."""
        try:
            self.db.execute("DELETE FROM users WHERE id = ?", (user_id,))
            self.db.commit()
            return True
        except Exception as e:
            print(f"Error deleting user: {e}")
            return False

    def user_exists(self, username: str) -> bool:
        """Check if user exists."""
        try:
            cursor = self.db.execute(
                "SELECT 1 FROM users WHERE username = ? LIMIT 1",
                (username,)
            )
            return cursor.fetchone() is not None
        except Exception as e:
            print(f"Error checking user existence: {e}")
            return False

    @staticmethod
    def _row_to_user(row) -> User:
        """Convert database row to User object."""
        return User(
            id=row[0],
            username=row[1],
            email=row[2],
            password_hash=row[3],
            role=row[4],
            is_active=bool(row[5]),
            created_at=row[6],
            last_login=row[7]
        )
