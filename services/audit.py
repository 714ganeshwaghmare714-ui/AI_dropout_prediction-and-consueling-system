from flask_login import current_user
from database import db
from models import AuditLog

def audit(action, entity_type, entity_id=None):
    user_id = current_user.id if current_user.is_authenticated else None
    db.session.add(AuditLog(user_id=user_id, action=action, entity_type=entity_type, entity_id=entity_id))
