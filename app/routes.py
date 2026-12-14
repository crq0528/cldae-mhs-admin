"""All routes for the demo admin system."""
from datetime import datetime
from functools import wraps

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import or_
from sqlalchemy.orm import joinedload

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

RISK_BADGE = {
    "green": "success",
    "yellow": "warning",
    "red": "danger",
}


def login_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("请先登录", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return wrapped


def get_current_user():
    uid = session.get("user_id")
    return User.query.get(uid) if uid else None


def emotion_records_to_chart(records):
    """Serialize emotion rows for Chart.js timelines."""
    return [
        {
            "t": r.recorded_at.strftime("%H:%M:%S"),
            "label": r.emotion_label,
            "label_cn": r.emotion_cn,
            "confidence": float(r.confidence or 0),
            "prob_moved": float(r.prob_moved or 0),
            "prob_anger": float(r.prob_anger or 0),
            "prob_nervousness": float(r.prob_nervousness or 0),
        }
        for r in records
    ]


def register_routes(app: Flask) -> None:
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if session.get("user_id"):
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            user = User.query.filter_by(username=username, is_active=True).first()
            if user and user.check_password(password):
                session["user_id"] = user.id
                session["username"] = user.username
                session["role"] = user.role
                flash(f"欢迎回来，{user.display_name}", "success")
                return redirect(url_for("dashboard"))
            flash("用户名或密码错误", "danger")
        return render_template("auth/login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("已退出登录", "info")
        return redirect(url_for("login"))

    @app.route("/")
    @login_required
    def dashboard():
        stats = {
            "visitors": Visitor.query.count(),
            "sessions": ScreeningSession.query.count(),
            "sessions_today": ScreeningSession.query.filter(
                ScreeningSession.started_at >= datetime.utcnow().replace(hour=0, minute=0, second=0)
            ).count(),
            "reports": ScreeningReport.query.count(),
            "emotions": EmotionRecord.query.count(),
            "assessments": HealthAssessment.query.count(),
            "devices_online": Device.query.filter_by(status="online").count(),
            "yellow_red": HealthAssessment.query.filter(
                HealthAssessment.risk_level.in_(["yellow", "red"])
            ).count(),
        }
        recent_sessions = (
            ScreeningSession.query.order_by(ScreeningSession.started_at.desc()).limit(8).all()
        )
        risk_dist = {
            "green": HealthAssessment.query.filter_by(risk_level="green").count(),
            "yellow": HealthAssessment.query.filter_by(risk_level="yellow").count(),
            "red": HealthAssessment.query.filter_by(risk_level="red").count(),
        }
        active_model = ModelConfig.query.filter_by(is_active=True).first()
        return render_template(
            "dashboard/index.html",
            stats=stats,
            recent_sessions=recent_sessions,
            risk_dist=risk_dist,
            active_model=active_model,
            user=get_current_user(),
        )

    @app.route("/agents")
    @login_required
    def agent_catalog():
        stats = {
            "sessions": ScreeningSession.query.count(),
            "emotions": EmotionRecord.query.count(),
            "assessments": HealthAssessment.query.count(),
            "reports": ScreeningReport.query.count(),
            "devices_online": Device.query.filter_by(status="online").count(),
            "yellow_red": HealthAssessment.query.filter(
                HealthAssessment.risk_level.in_(["yellow", "red"])
            ).count(),
        }
        active_model = ModelConfig.query.filter_by(is_active=True).first()

        def setting_val(key, default):
            item = SystemSetting.query.filter_by(key=key).first()
            return item.value if item else default

        thresholds = {
            "yellow": setting_val("negative_threshold_yellow", "0.60"),
            "red": setting_val("negative_threshold_red", "0.75"),
        }
        return render_template(
            "agents/catalog.html",
            stats=stats,
            active_model=active_model,
            thresholds=thresholds,
            user=get_current_user(),
        )

    # ---- Visitors ----
    @app.route("/visitors")
    @login_required
    def visitor_list():
        q = request.args.get("q", "").strip()
        gender = request.args.get("gender", "")
        query = Visitor.query
        if q:
            query = query.filter(
                or_(Visitor.name.contains(q), Visitor.code.contains(q), Visitor.phone.contains(q))
            )
        if gender:
            query = query.filter_by(gender=gender)
        visitors = query.order_by(Visitor.created_at.desc()).all()
        return render_template("visitors/list.html", visitors=visitors, q=q, gender=gender, user=get_current_user())

    @app.route("/visitors/<int:vid>")
    @login_required
    def visitor_detail(vid):
        visitor = Visitor.query.get_or_404(vid)
        sessions = visitor.sessions.order_by(ScreeningSession.started_at.desc()).all()
        return render_template("visitors/detail.html", visitor=visitor, sessions=sessions, user=get_current_user())

    @app.route("/visitors/new", methods=["GET", "POST"])
    @app.route("/visitors/<int:vid>/edit", methods=["GET", "POST"])
    @login_required
    def visitor_form(vid=None):
        visitor = Visitor.query.get(vid) if vid else None
        if request.method == "POST":
            data = {
                "code": request.form.get("code", "").strip(),
                "name": request.form.get("name", "").strip(),
                "gender": request.form.get("gender"),
                "age": request.form.get("age") or None,
                "phone": request.form.get("phone", "").strip(),
                "notes": request.form.get("notes", "").strip(),
            }
            if not data["code"] or not data["name"]:
                flash("编号和姓名为必填项", "danger")
                return render_template("visitors/form.html", visitor=visitor, data=data, user=get_current_user())
            if visitor:
                for k, v in data.items():
                    setattr(visitor, k, int(v) if k == "age" and v else v)
            else:
                if Visitor.query.filter_by(code=data["code"]).first():
                    flash("来访者编号已存在", "danger")
                    return render_template("visitors/form.html", visitor=None, data=data, user=get_current_user())
                visitor = Visitor(**{k: (int(v) if k == "age" and v else v) for k, v in data.items()})
                db.session.add(visitor)
            db.session.commit()
            flash("保存成功", "success")
            return redirect(url_for("visitor_detail", vid=visitor.id))
        data = visitor and {
            "code": visitor.code,
            "name": visitor.name,
            "gender": visitor.gender,
            "age": visitor.age,
            "phone": visitor.phone,
            "notes": visitor.notes,
        }
        return render_template("visitors/form.html", visitor=visitor, data=data, user=get_current_user())

    @app.route("/visitors/<int:vid>/delete", methods=["POST"])
    @login_required
    def visitor_delete(vid):
        visitor = Visitor.query.get_or_404(vid)
        db.session.delete(visitor)
        db.session.commit()
        flash("已删除来访者", "info")
        return redirect(url_for("visitor_list"))

    # ---- Sessions ----
    @app.route("/sessions")
    @login_required
    def session_list():
        q = request.args.get("q", "").strip()
        stype = request.args.get("type", "")
        status = request.args.get("status", "")
        risk = request.args.get("risk", "")
        query = ScreeningSession.query.join(Visitor)
        if q:
            query = query.filter(
                or_(ScreeningSession.session_no.contains(q), Visitor.name.contains(q))
            )
        if stype:
            query = query.filter(ScreeningSession.session_type == stype)
        if status:
            query = query.filter(ScreeningSession.status == status)
        if risk:
            query = query.join(HealthAssessment).filter(HealthAssessment.risk_level == risk)
        sessions = query.order_by(ScreeningSession.started_at.desc()).all()
        return render_template(
            "sessions/list.html",
            sessions=sessions,
            q=q,
            stype=stype,
            status=status,
            risk=risk,
            user=get_current_user(),
        )

    @app.route("/sessions/<int:sid>")
    @login_required
    def session_detail(sid):
        sess = ScreeningSession.query.get_or_404(sid)
        emotions = sess.emotion_records.order_by(EmotionRecord.recorded_at).all()
        return render_template(
            "sessions/detail.html",
            sess=sess,
            emotions=emotions,
            emotion_chart_data=emotion_records_to_chart(emotions),
            user=get_current_user(),
        )

    @app.route("/sessions/new", methods=["GET", "POST"])
    @app.route("/sessions/<int:sid>/edit", methods=["GET", "POST"])
    @login_required
    def session_form(sid=None):
        sess = ScreeningSession.query.get(sid) if sid else None
        visitors = Visitor.query.order_by(Visitor.name).all()
        devices = Device.query.all()
        if request.method == "POST":
            visitor_id = request.form.get("visitor_id", type=int)
            if not visitor_id:
                flash("请选择来访者", "danger")
                return render_template(
                    "sessions/form.html",
                    sess=sess,
                    visitors=visitors,
                    devices=devices,
                    form=request.form,
                    user=get_current_user(),
                )
            fields = {
                "visitor_id": visitor_id,
                "device_id": request.form.get("device_id", type=int) or None,
                "session_type": request.form.get("session_type", "初筛"),
                "status": request.form.get("status", "进行中"),
                "duration_minutes": request.form.get("duration_minutes", type=int) or None,
                "phq9_score": request.form.get("phq9_score", type=int) or None,
                "gad7_score": request.form.get("gad7_score", type=int) or None,
                "notes": request.form.get("notes", "").strip(),
            }
            if sess:
                for k, v in fields.items():
                    setattr(sess, k, v)
            else:
                no = f"S{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
                sess = ScreeningSession(session_no=no, operator_id=session.get("user_id"), **fields)
                db.session.add(sess)
            db.session.commit()
            flash("保存成功", "success")
            return redirect(url_for("session_detail", sid=sess.id))
        return render_template(
            "sessions/form.html",
            sess=sess,
            visitors=visitors,
            devices=devices,
            form=None,
            user=get_current_user(),
        )

    @app.route("/sessions/<int:sid>/delete", methods=["POST"])
    @login_required
    def session_delete(sid):
        sess = ScreeningSession.query.get_or_404(sid)
        db.session.delete(sess)
        db.session.commit()
        flash("已删除筛查运行", "info")
        return redirect(url_for("session_list"))

    # ---- Emotions ----
    @app.route("/emotions")
    @login_required
    def emotion_list():
        q = request.args.get("q", "").strip()
        label = request.args.get("label", "")
        session_id = request.args.get("session_id", type=int)

        query = EmotionRecord.query.join(ScreeningSession).options(
            joinedload(EmotionRecord.session).joinedload(ScreeningSession.visitor)
        )
        if q:
            query = query.filter(ScreeningSession.session_no.contains(q))
        if label:
            query = query.filter(EmotionRecord.emotion_label == label)
        if session_id:
            query = query.filter(EmotionRecord.session_id == session_id)
        records = query.order_by(EmotionRecord.recorded_at.desc()).limit(200).all()

        sessions = (
            ScreeningSession.query.options(joinedload(ScreeningSession.visitor))
            .order_by(ScreeningSession.started_at.desc())
            .all()
        )
        selected_session = ScreeningSession.query.get(session_id) if session_id else None
        chart_records = []
        if selected_session:
            chart_src = (
                selected_session.emotion_records.order_by(EmotionRecord.recorded_at).all()
            )
            chart_records = emotion_records_to_chart(chart_src)

        return render_template(
            "emotions/list.html",
            records=records,
            q=q,
            label=label,
            sessions=sessions,
            selected_session=selected_session,
            chart_records=chart_records,
            user=get_current_user(),
        )

    # ---- Assessments ----
    @app.route("/assessments")
    @login_required
    def assessment_list():
        risk = request.args.get("risk", "")
        query = HealthAssessment.query
        if risk:
            query = query.filter_by(risk_level=risk)
        items = query.order_by(HealthAssessment.assessed_at.desc()).all()
        return render_template("assessments/list.html", items=items, risk=risk, user=get_current_user())

    @app.route("/assessments/<int:aid>")
    @login_required
    def assessment_detail(aid):
        item = HealthAssessment.query.get_or_404(aid)
        return render_template("assessments/detail.html", item=item, user=get_current_user())

    # ---- Reports ----
    @app.route("/reports")
    @login_required
    def report_list():
        q = request.args.get("q", "").strip()
        query = ScreeningReport.query
        if q:
            query = query.filter(
                or_(ScreeningReport.report_no.contains(q), ScreeningReport.title.contains(q))
            )
        reports = query.order_by(ScreeningReport.generated_at.desc()).all()
        return render_template("reports/list.html", reports=reports, q=q, user=get_current_user())

    @app.route("/reports/<int:rid>")
    @login_required
    def report_detail(rid):
        report = ScreeningReport.query.get_or_404(rid)
        return render_template("reports/detail.html", report=report, user=get_current_user())

    # ---- Devices ----
    @app.route("/devices")
    @login_required
    def device_list():
        status = request.args.get("status", "")
        query = Device.query
        if status:
            query = query.filter_by(status=status)
        devices = query.order_by(Device.id).all()
        return render_template("devices/list.html", devices=devices, status=status, user=get_current_user())

    @app.route("/devices/<int:did>")
    @login_required
    def device_detail(did):
        device = Device.query.get_or_404(did)
        sessions = ScreeningSession.query.filter_by(device_id=did).order_by(
            ScreeningSession.started_at.desc()
        ).limit(10).all()
        return render_template("devices/detail.html", device=device, sessions=sessions, user=get_current_user())

    @app.route("/devices/new", methods=["GET", "POST"])
    @app.route("/devices/<int:did>/edit", methods=["GET", "POST"])
    @login_required
    def device_form(did=None):
        device = Device.query.get(did) if did else None
        if request.method == "POST":
            data = {
                "name": request.form.get("name", "").strip(),
                "model": request.form.get("model", "").strip(),
                "serial_no": request.form.get("serial_no", "").strip(),
                "status": request.form.get("status", "offline"),
                "channels": request.form.get("channels", type=int) or 14,
                "sample_rate": request.form.get("sample_rate", type=int) or 128,
                "notes": request.form.get("notes", "").strip(),
            }
            if device:
                for k, v in data.items():
                    setattr(device, k, v)
            else:
                device = Device(**data)
                db.session.add(device)
            db.session.commit()
            flash("保存成功", "success")
            return redirect(url_for("device_detail", did=device.id))
        return render_template("devices/form.html", device=device, user=get_current_user())

    @app.route("/devices/<int:did>/delete", methods=["POST"])
    @login_required
    def device_delete(did):
        device = Device.query.get_or_404(did)
        db.session.delete(device)
        db.session.commit()
        flash("已删除设备", "info")
        return redirect(url_for("device_list"))

    # ---- Models ----
    @app.route("/models")
    @login_required
    def model_list():
        models = ModelConfig.query.order_by(ModelConfig.is_active.desc(), ModelConfig.id).all()
        return render_template("models/list.html", models=models, user=get_current_user())

    @app.route("/models/<int:mid>")
    @login_required
    def model_detail(mid):
        model = ModelConfig.query.get_or_404(mid)
        return render_template("models/detail.html", model=model, user=get_current_user())

    @app.route("/models/<int:mid>/activate", methods=["POST"])
    @login_required
    def model_activate(mid):
        ModelConfig.query.update({ModelConfig.is_active: False})
        model = ModelConfig.query.get_or_404(mid)
        model.is_active = True
        db.session.commit()
        flash(f"已激活模型 {model.name}", "success")
        return redirect(url_for("model_detail", mid=mid))

    # ---- Settings ----
    @app.route("/settings", methods=["GET", "POST"])
    @login_required
    def settings():
        if request.method == "POST":
            for key in request.form:
                if key.startswith("setting_"):
                    k = key.replace("setting_", "", 1)
                    item = SystemSetting.query.filter_by(key=k).first()
                    if item:
                        item.value = request.form.get(key, "")
            db.session.commit()
            flash("策略配置已保存", "success")
            return redirect(url_for("settings"))
        items = SystemSetting.query.order_by(SystemSetting.id).all()
        users = User.query.order_by(User.id).all()
        return render_template("settings/index.html", items=items, users=users, user=get_current_user())

    app.jinja_env.globals["RISK_BADGE"] = RISK_BADGE
