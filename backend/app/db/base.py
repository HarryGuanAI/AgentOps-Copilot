from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# Alembic 通过导入这些模块收集 metadata。避免在各迁移脚本中重复维护模型列表。
from app.modules.agents import models as _agents_models  # noqa: E402,F401
from app.modules.alerts import models as _alerts_models  # noqa: E402,F401
from app.modules.copilot import models as _copilot_models  # noqa: E402,F401
from app.modules.evaluations import models as _evaluations_models  # noqa: E402,F401
from app.modules.reports import models as _reports_models  # noqa: E402,F401
from app.modules.runs import models as _runs_models  # noqa: E402,F401
