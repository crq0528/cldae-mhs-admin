"""Initialize demo data for local presentation."""
import random
from datetime import datetime, timedelta

from app.extensions import db
from app.models import (
    Device,
    EmotionRecord,
    HealthAssessment,
    ModelConfig,
    ScreeningReport,
    ScreeningSession,
    SystemSetting,
    User,
    Visitor,
)


def seed_database(force: bool = False) -> None:
    if not force and User.query.first():
        return

    if force:
        db.drop_all()
        db.create_all()

    _seed_users()
    _seed_devices()
    _seed_models()
    _seed_settings()
    _seed_visitors_and_sessions()
    db.session.commit()


def _seed_users() -> None:
    admin = User(username="admin", display_name="系统管理员", role="admin")
    admin.set_password("admin123")
    counselor = User(username="counselor", display_name="张咨询师", role="counselor")
    counselor.set_password("counselor123")
    readonly = User(username="viewer", display_name="只读用户", role="readonly")
    readonly.set_password("viewer123")
    db.session.add_all([admin, counselor, readonly])


def _seed_devices() -> None:
    devices = [
        Device(
            name="筛查室-A设备",
            model="Emotiv EPOC X",
            serial_no="EPOC-2024-001",
            status="online",
            last_connected_at=datetime.utcnow() - timedelta(hours=1),
        ),
        Device(
            name="筛查室-B设备",
            model="Emotiv EPOC X",
            serial_no="EPOC-2024-002",
            status="offline",
            last_connected_at=datetime.utcnow() - timedelta(days=2),
        ),
        Device(
            name="备用设备",
            model="Emotiv Insight",
            serial_no="INS-2023-008",
            status="maintenance",
            channels=5,
            notes="电极待更换",
        ),
    ]
    db.session.add_all(devices)


def _seed_models() -> None:
    models = [
        ModelConfig(
            name="CLDAE-MAN",
            version="v1.0",
            task_type="MAN三分类",
            weight_path="checkpoints/cldae_man_finetune.pth",
            accuracy_within=95.12,
            accuracy_cross=75.29,
            is_active=True,
            description="MAN数据集微调权重，用于感动/愤怒/紧张三分类筛查",
        ),
        ModelConfig(
            name="CLDAE-DEAP",
            version="v0.9",
            task_type="DEAP效价唤醒",
            weight_path="checkpoints/cldae_deap_finetune.pth",
            accuracy_within=90.18,
            accuracy_cross=70.15,
            is_active=False,
            description="DEAP四任务模型，备用",
        ),
    ]
    db.session.add_all(models)


def _seed_settings() -> None:
    settings = [
        SystemSetting(key="system_name", value="CLDAE-MHS 情绪辅助筛查系统", description="系统名称"),
        SystemSetting(key="negative_threshold_yellow", value="0.60", description="黄色预警负性情绪占比阈值"),
        SystemSetting(key="negative_threshold_red", value="0.75", description="红色预警负性情绪占比阈值"),
        SystemSetting(key="window_seconds", value="3", description="EEG分析窗口长度(秒)"),
        SystemSetting(key="confidence_threshold", value="0.60", description="识别置信度阈值"),
        SystemSetting(key="disclaimer", value="本系统用于情绪状态辅助筛查，不能替代临床诊断。", description="免责声明"),
    ]
    db.session.add_all(settings)


def _seed_visitors_and_sessions() -> None:
    visitors_data = [
        ("V2026001", "李明", "男", 22, "138****1001", "高校学生，首次筛查"),
        ("V2026002", "王芳", "女", 35, "139****2002", "社区来访，焦虑倾向自述"),
        ("V2026003", "陈浩", "男", 45, "137****3003", "复筛随访"),
        ("V2026004", "赵雪", "女", 28, "136****4004", "心理咨询机构转介"),
        ("V2026005", "刘洋", "男", 19, "135****5005", "考前压力筛查"),
    ]
    visitors = []
    for code, name, gender, age, phone, notes in visitors_data:
        v = Visitor(code=code, name=name, gender=gender, age=age, phone=phone, notes=notes)
        visitors.append(v)
        db.session.add(v)
    db.session.flush()

    counselor = User.query.filter_by(username="counselor").first()
    device = Device.query.filter_by(status="online").first()
    emotions = ["moved", "anger", "nervousness"]
    weights = {"moved": 0.35, "anger": 0.30, "nervousness": 0.35}

    for i, visitor in enumerate(visitors):
        for j, stype in enumerate(["初筛", "复筛", "随访"][: 2 if i < 3 else 1]):
            started = datetime.utcnow() - timedelta(days=10 - i * 2 - j, hours=j * 3)
            session = ScreeningSession(
                session_no=f"S{started.strftime('%Y%m%d')}{visitor.id:03d}{j}",
                visitor_id=visitor.id,
                operator_id=counselor.id if counselor else None,
                device_id=device.id if device else None,
                session_type=stype,
                status="已完成",
                started_at=started,
                ended_at=started + timedelta(minutes=8 + j),
                duration_minutes=8 + j,
                phq9_score=random.randint(3, 14) if j == 0 else random.randint(2, 10),
                gad7_score=random.randint(2, 12) if j == 0 else random.randint(1, 8),
                notes="演示数据：静息监测5分钟" if j == 0 else "演示数据：随访对比",
            )
            db.session.add(session)
            db.session.flush()

            neg_count = 0
            records = []
            for k in range(20):
                label = random.choices(emotions, weights=[weights[e] for e in emotions])[0]
                if label != "moved":
                    neg_count += 1
                probs = _random_probs(label)
                records.append(
                    EmotionRecord(
                        session_id=session.id,
                        recorded_at=started + timedelta(seconds=3 * k),
                        emotion_label=label,
                        confidence=round(random.uniform(0.62, 0.96), 3),
                        prob_moved=probs[0],
                        prob_anger=probs[1],
                        prob_nervousness=probs[2],
                    )
                )
            db.session.add_all(records)

            neg_ratio = neg_count / 20
            risk = "green" if neg_ratio < 0.55 else ("yellow" if neg_ratio < 0.72 else "red")
            assessment = HealthAssessment(
                session_id=session.id,
                negative_ratio=round(neg_ratio, 3),
                positive_ratio=round(1 - neg_ratio, 3),
                volatility_index=round(random.uniform(0.15, 0.45), 3),
                risk_level=risk,
                summary=f"负性情绪占比 {neg_ratio:.0%}，波动指数中等。",
                suggestion={
                    "green": "指标在正常波动范围，建议定期关注。",
                    "yellow": "负性情绪偏高，建议进一步量表评估与访谈。",
                    "red": "负性情绪持续占优，建议尽快寻求专业心理咨询或医疗评估。",
                }[risk],
            )
            db.session.add(assessment)

            report = ScreeningReport(
                report_no=f"R{session.session_no}",
                session_id=session.id,
                title=f"{visitor.name} - {stype}筛查报告",
                content=(
                    f"来访者：{visitor.name}（{visitor.code}）\n"
                    f"筛查类型：{stype}\n"
                    f"负性情绪占比：{neg_ratio:.1%}\n"
                    f"风险提示：{assessment.suggestion}\n\n"
                    "【免责声明】本报告仅供辅助筛查，不能替代临床诊断。"
                ),
                generated_by=counselor.id if counselor else None,
            )
            db.session.add(report)


def _random_probs(label: str) -> tuple:
    probs = {"moved": 0.33, "anger": 0.33, "nervousness": 0.34}
    probs[label] = round(random.uniform(0.55, 0.85), 3)
    rest = 1 - probs[label]
    others = [k for k in probs if k != label]
    probs[others[0]] = round(rest * 0.55, 3)
    probs[others[1]] = round(rest * 0.45, 3)
    return probs["moved"], probs["anger"], probs["nervousness"]
