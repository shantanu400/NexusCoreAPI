"""
Authentication Service
======================
Service: NexusCoreAPI - Authentication & Authorization Module

BUSINESS LOGIC for authentication:
- Registration rules
- Login verification
- Token management

WHY SERVICE LAYER?
Routes should NOT contain business logic.

Bad:
  @router.post("/register")
  async def register():
      check email...
      hash password...
      create user...
      send email...
      # 50 lines of logic in route

Good:
  @router.post("/register")
  async def register():
      user = await auth_service.register(data)
      return user
      # clean, short, testable

ANALOGY:
Route = receptionist (takes request, returns response)
Service = manager (makes decisions, applies rules)
Repository = warehouse (stores/retrieves data)
"""


import logging
from sqlalchemy.ext.asyncio import AsyncSession
from app.kafka_app.producer import KafkaEventProducer
from datetime import datetime
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.core.exceptions import (
    AlreadyExistsException,
    UnauthorizedException,
    NotFoundException,
)
from app.core.config import get_settings
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import RegisterRequest, TokenResponse

logger = logging.getLogger(__name__)


class AuthService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)

    async def register(self, data: RegisterRequest) -> User:
        """
        Register a new user.

        BUSINESS RULES:
        1. Email must not already exist
        2. Password must be hashed before storing
        3. Default role is USER
        4. User starts as active

        FLOW:
        Client → Route → Service.register() → Repository → Database
        """
        # Rule 1: Check duplicate email
        existing = await self.user_repo.get_by_email(data.email)
        if existing:
            raise AlreadyExistsException("User", data.email)

        # Rule 2: Hash password
        hashed = hash_password(data.password)

        # Rule 3: Create user with default role
        # Generate username from email (part before @)
        username = data.email.split("@")[0]
        
        user = User(
            email=data.email,
            username=username,
            hashed_password=hashed,
            full_name=data.full_name,
            role=UserRole.USER,   # Assigned to user what kind of role this user will be having using the the ENUM class UserRole
        )

        user = await self.user_repo.create(user)

        settings = get_settings()
        await KafkaEventProducer.publish(
            topic=settings.kafka_topic_user_events,
            event={
                "type": "user.registered",
                "user_id": user.id,
                "email": user.email,
                "role": user.role.value,
                "timestamp": datetime.utcnow().isoformat(),
            },
        )

        logger.info(f"New user registered: {user.email}")

        # FUTURE: trigger background job for welcome email
        # send_welcome_email.delay(user.email, user.full_name)

        # FUTURE: publish Kafka event
        # await kafka_producer.send("user-events", {"type": "user.registered", ...})

        return user

    async def login(self, email: str, password: str) -> TokenResponse:
        """
        Authenticate user and return tokens.

        SECURITY FLOW:
        1. Find user by email
        2. Verify password against hash
        3. Check if account is active
        4. Generate access + refresh tokens
        5. Return tokens

        IMPORTANT SECURITY PRACTICE:
        Return same error for "user not found" and "wrong password"
        Why? To prevent attackers from knowing which emails exist.
        """
        # Step 1: Find user
        user = await self.user_repo.get_by_email(email)
        if not user:
            # Don't say "user not found" — say generic message
            logger.warning(f"Login attempt for non-existent email: {email}")
            raise UnauthorizedException("Invalid email or password")

        # Step 2: Verify password
        if not verify_password(password, user.hashed_password):
            logger.warning(f"Failed login for: {email}")
            raise UnauthorizedException("Invalid email or password")

        # Step 3: Check active
        if not user.is_active:
            logger.warning(f"Login attempt on deactivated account: {email}")
            raise UnauthorizedException("Account is deactivated")

        # Step 4: Generate tokens
        access_token = create_access_token(
            user_id=user.id,
            role=user.role.value,
        )
        refresh_token = create_refresh_token(
            user_id=user.id,
            role=user.role.value,
        )

        logger.info(f"User logged in: {email}")

        # Step 5: Return tokens
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def refresh_tokens(self, refresh_token: str) -> TokenResponse:
        """
        Get new access token using refresh token.

        WHY?
        Access token expires in 15 min.
        Instead of forcing user to login again,
        use refresh token to get new access token silently.
        """
        # Decode refresh token
        payload = decode_token(refresh_token)

        # Must be refresh type
        if payload.get("type") != "refresh":
            raise UnauthorizedException("Invalid token type")

        # Check user still exists and is active
        user_id = int(payload["sub"])
        user = await self.user_repo.get_by_id(user_id)

        if not user or not user.is_active:
            raise UnauthorizedException("User not found or inactive")

        # Create new access token
        new_access = create_access_token(
            user_id=user.id,
            role=user.role.value,
        )

        logger.info(f"Token refreshed for user: {user.email}")

        return TokenResponse(
            access_token=new_access,
            refresh_token=refresh_token,  # return same refresh token
        )