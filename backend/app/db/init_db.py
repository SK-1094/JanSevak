from app.db.database import engine, Base
import app.models.user  # noqa
import app.models.department  # noqa
import app.models.complaint  # noqa
import app.models.notification  # noqa
import app.models.activity_log  # noqa


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
