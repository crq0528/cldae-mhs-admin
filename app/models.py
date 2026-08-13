from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    display_name = db.Column(db.String(64), nullable=False)
    role = db.Column(db.String(32), default="counselor")  # admin / counselor / readonly
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password, method="pbkdf2:sha256")

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


class Visitor(db.Model):
    __tablename__ = "visitors"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), unique=True, nullable=False)
    name = db.Column(db.String(64), nullable=False)
    gender = db.Column(db.String(8))
    age = db.Column(db.Integer)
    phone = db.Column(db.String(32))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sessions = db.relationship(
        "ScreeningSession", back_populates="visitor", lazy="dynamic", cascade="all, delete-orphan"
    )


class Device(db.Model):
    __tablename__ = "devices"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    model = db.Column(db.String(64), default="Emotiv EPOC X")
    serial_no = db.Column(db.String(64), unique=True)
    status = db.Column(db.String(16), default="offline")  # online / offline / maintenance
    channels = db.Column(db.Integer, default=14)
    sample_rate = db.Column(db.Integer, default=128)
    last_connected_at = db.Column(db.DateTime)
    notes = db.Column(db.Text)


class ModelConfig(db.Model):
    __tablename__ = "model_configs"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    version = db.Column(db.String(32), nullable=False)
    task_type = db.Column(db.String(32), default="MAN三分类")
    weight_path = db.Column(db.String(256))
    accuracy_within = db.Column(db.Float)
    accuracy_cross = db.Column(db.Float)
    is_active = db.Column(db.Boolean, default=False)
    description = db.Column(db.Text)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ScreeningSession(db.Model):
    __tablename__ = "screening_sessions"
    id = db.Column(db.Integer, primary_key=True)
    session_no = db.Column(db.String(32), unique=True, nullable=False)
    visitor_id = db.Column(db.Integer, db.ForeignKey("visitors.id"), nullable=False)
    operator_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    device_id = db.Column(db.Integer, db.ForeignKey("devices.id"))
    session_type = db.Column(db.String(16), default="初筛")  # 初筛/复筛/随访
    status = db.Column(db.String(16), default="进行中")  # 进行中/已完成/已取消
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    ended_at = db.Column(db.DateTime)
    duration_minutes = db.Column(db.Integer)
    notes = db.Column(db.Text)
    phq9_score = db.Column(db.Integer)
    gad7_score = db.Column(db.Integer)

    visitor = db.relationship("Visitor", back_populates="sessions")
    operator = db.relationship("User")
    device = db.relationship("Device")
    emotion_records = db.relationship(
        "EmotionRecord", back_populates="session", lazy="dynamic", cascade="all, delete-orphan"
    )
    assessment = db.relationship(
        "HealthAssessment", back_populates="session", uselist=False, cascade="all, delete-orphan"
    )
    report = db.relationship(
        "ScreeningReport", back_populates="session", uselist=False, cascade="all, delete-orphan"
    )


class EmotionRecord(db.Model):
    __tablename__ = "emotion_records"
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("screening_sessions.id"), nullable=False)
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow)
    emotion_label = db.Column(db.String(16), nullable=False)  # moved / anger / nervousness
    confidence = db.Column(db.Float, nullable=False)
    prob_moved = db.Column(db.Float)
    prob_anger = db.Column(db.Float)
    prob_nervousness = db.Column(db.Float)

    session = db.relationship("ScreeningSession", back_populates="emotion_records")

    @property
    def emotion_cn(self) -> str:
        return {"moved": "感动", "anger": "愤怒", "nervousness": "紧张"}.get(self.emotion_label, self.emotion_label)


class HealthAssessment(db.Model):
    __tablename__ = "health_assessments"
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("screening_sessions.id"), unique=True, nullable=False)
    negative_ratio = db.Column(db.Float)
    positive_ratio = db.Column(db.Float)
    volatility_index = db.Column(db.Float)
    risk_level = db.Column(db.String(8), default="green")  # green / yellow / red
    summary = db.Column(db.Text)
    suggestion = db.Column(db.Text)
    assessed_at = db.Column(db.DateTime, default=datetime.utcnow)

    session = db.relationship("ScreeningSession", back_populates="assessment")

    @property
    def risk_label(self) -> str:
        return {"green": "正常关注", "yellow": "建议进一步评估", "red": "建议尽快咨询"}.get(
            self.risk_level, self.risk_level
        )


class ScreeningReport(db.Model):
    __tablename__ = "screening_reports"
    id = db.Column(db.Integer, primary_key=True)
    report_no = db.Column(db.String(32), unique=True, nullable=False)
    session_id = db.Column(db.Integer, db.ForeignKey("screening_sessions.id"), unique=True, nullable=False)
    title = db.Column(db.String(128))
    content = db.Column(db.Text)
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)
    generated_by = db.Column(db.Integer, db.ForeignKey("users.id"))

    session = db.relationship("ScreeningSession", back_populates="report")
    author = db.relationship("User")


class SystemSetting(db.Model):
    __tablename__ = "system_settings"
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(64), unique=True, nullable=False)
    value = db.Column(db.Text)
    description = db.Column(db.String(256))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
