from passlib.context import CryptContext
import jwt

# Налаштування для хешування паролів
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = "my_super_secret_key" # В реальних проєктах це ховають у змінні оточення
ALGORITHM = "HS256"

def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(username: str):
    # Токен зберігатиме всередині ім'я користувача (sub = subject)
    return jwt.encode({"sub": username}, SECRET_KEY, algorithm=ALGORITHM)