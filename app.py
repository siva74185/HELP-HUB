
import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///help_hub.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

class User(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(100),nullable=False)
    email=db.Column(db.String(150),unique=True,nullable=False)
    phone=db.Column(db.String(20),nullable=False)
    password_hash=db.Column(db.String(255),nullable=False)
    role=db.Column(db.String(20),default="both")
    area=db.Column(db.String(120),nullable=False)
    blood_group=db.Column(db.String(5))
    is_admin=db.Column(db.Boolean,default=False)
    is_active=db.Column(db.Boolean,default=True)
    created_at=db.Column(db.DateTime,default=datetime.utcnow)

class Post(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey("user.id"),nullable=False)
    kind=db.Column(db.String(20),nullable=False)
    title=db.Column(db.String(150),nullable=False)
    category=db.Column(db.String(40),nullable=False)
    description=db.Column(db.Text,nullable=False)
    area=db.Column(db.String(120),nullable=False)
    blood_group=db.Column(db.String(5))
    status=db.Column(db.String(20),default="open")
    created_at=db.Column(db.DateTime,default=datetime.utcnow)
    owner=db.relationship("User",backref="posts")

class Match(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    post_id=db.Column(db.Integer,db.ForeignKey("post.id"),nullable=False)
    volunteer_id=db.Column(db.Integer,db.ForeignKey("user.id"),nullable=False)
    status=db.Column(db.String(20),default="pending")
    post=db.relationship("Post",backref="matches")
    volunteer=db.relationship("User")

class Message(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    match_id=db.Column(db.Integer,db.ForeignKey("match.id"),nullable=False)
    sender_id=db.Column(db.Integer,db.ForeignKey("user.id"),nullable=False)
    body=db.Column(db.Text,nullable=False)
    created_at=db.Column(db.DateTime,default=datetime.utcnow)
    sender=db.relationship("User")

def me():
    return db.session.get(User,session.get("uid")) if session.get("uid") else None

@app.context_processor
def inject(): return {"me":me()}
@app.route("/set-language/<lang>")
def set_language(lang):
    if lang in ["en", "ta"]:
        session["lang"] = lang

    return redirect(request.referrer or url_for("home"))
def login_required(fn):
    @wraps(fn)
    def inner(*a,**k):
        if not me():
            flash("Please login first.","warning")
            return redirect(url_for("login"))
        return fn(*a,**k)
    return inner
@app.route("/service-worker.js")
def service_worker():
    return app.send_static_file("service-worker.js")
@app.route("/")
def home():
    recent=Post.query.filter_by(kind="request",status="open").order_by(Post.created_at.desc()).limit(6).all()
    return render_template("home.html",recent=recent)

@app.route("/register",methods=["GET","POST"])
def register():
    if request.method=="POST":
        f=request.form
        email=f["email"].strip().lower()
        if User.query.filter_by(email=email).first():
            flash("Email already registered.","danger")
        elif len(f["password"])<8:
            flash("Password must be at least 8 characters.","danger")
        else:
            u=User(name=f["name"],email=email,phone=f["phone"],
              password_hash=generate_password_hash(f["password"]),role=f["role"],
              area=f["area"],blood_group=f.get("blood_group") or None)
            db.session.add(u); db.session.commit(); session["uid"]=u.id
            return redirect(url_for("dashboard"))
    return render_template("register.html")

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=User.query.filter_by(email=request.form["email"].lower().strip()).first()
        if u and u.is_active and check_password_hash(u.password_hash,request.form["password"]):
            session.clear(); session["uid"]=u.id
            return redirect(url_for("dashboard"))
        flash("Invalid login details.","danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    u=me()
    mine=Post.query.filter_by(user_id=u.id).order_by(Post.created_at.desc()).all()
    requests=Post.query.filter_by(kind="request",status="open").filter(Post.user_id!=u.id).all()
    requests.sort(key=lambda p:(p.area.lower()!=u.area.lower(),p.category!="Blood"))
    matches=Match.query.filter((Match.volunteer_id==u.id)|(Match.post.has(user_id=u.id))).all()
    return render_template("dashboard.html",mine=mine,requests=requests,matches=matches)

@app.route("/post",methods=["GET","POST"])
@login_required
def create_post():
    if request.method=="POST":
        f=request.form
        p=Post(user_id=me().id,kind=f["kind"],title=f["title"],category=f["category"],
          description=f["description"],area=f["area"],blood_group=f.get("blood_group") or None)
        db.session.add(p); db.session.commit()
        flash("Your post has been published.","success")
        return redirect(url_for("dashboard"))
    return render_template("post.html")

@app.route("/posts")
def posts():
    kind=request.args.get("kind","request")
    q=Post.query.filter_by(kind=kind,status="open")
    if request.args.get("area"): q=q.filter(Post.area.ilike("%"+request.args["area"]+"%"))
    if request.args.get("category"): q=q.filter_by(category=request.args["category"])
    return render_template("posts.html",items=q.order_by(Post.created_at.desc()).all(),kind=kind)

@app.route("/respond/<int:pid>",methods=["POST"])
@login_required
def respond(pid):
    p=db.get_or_404(Post,pid); u=me()
    if p.kind!="request" or p.user_id==u.id: abort(403)
    if u.role not in ("volunteer","both"):
        flash("Your account is not registered as a volunteer.","warning")
    elif not Match.query.filter_by(post_id=pid,volunteer_id=u.id).first():
        db.session.add(Match(post_id=pid,volunteer_id=u.id)); db.session.commit()
        flash("Your offer to help was sent.","success")
    return redirect(url_for("dashboard"))

@app.route("/match/<int:mid>",methods=["POST"])
@login_required
def match_status(mid):
    m=db.get_or_404(Match,mid); u=me()
    if u.id not in (m.post.user_id,m.volunteer_id): abort(403)
    status=request.form["status"]
    if status not in ("accepted","declined","completed"): abort(400)
    if status=="completed" and u.id!=m.post.user_id: abort(403)
    m.status=status
    if status=="completed": m.post.status="completed"
    db.session.commit(); return redirect(url_for("dashboard"))

@app.route("/chat/<int:mid>",methods=["GET","POST"])
@login_required
def chat(mid):
    m=db.get_or_404(Match,mid); u=me()
    if u.id not in (m.post.user_id,m.volunteer_id) or m.status!="accepted": abort(403)
    if request.method=="POST":
        body=request.form["body"].strip()
        if body:
            db.session.add(Message(match_id=mid,sender_id=u.id,body=body)); db.session.commit()
        return redirect(url_for("chat",mid=mid))
    messages=Message.query.filter_by(match_id=mid).order_by(Message.created_at).all()
    return render_template("chat.html",match=m,messages=messages)

@app.route("/admin")
@login_required
def admin():
    if not me().is_admin: abort(403)
    return render_template("admin.html",users=User.query.all(),posts=Post.query.order_by(Post.created_at.desc()).all())

@app.route("/admin/toggle/<int:uid>",methods=["POST"])
@login_required
def toggle(uid):
    if not me().is_admin: abort(403)
    u=db.get_or_404(User,uid)
    if not u.is_admin: u.is_active=not u.is_active; db.session.commit()
    return redirect(url_for("admin"))

@app.cli.command("create-admin")
def create_admin():
    db.create_all()
    email=os.getenv("ADMIN_EMAIL","admin@helphub.local")
    if not User.query.filter_by(email=email).first():
        u=User(name="HELP HUB Admin",email=email,phone="0000000000",
          password_hash=generate_password_hash(os.getenv("ADMIN_PASSWORD","ChangeMe123!")),
          role="both",area="Admin",is_admin=True)
        db.session.add(u); db.session.commit()
        print("Admin created. Change the default password.")
    else: print("Admin already exists.")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )