
import os
import uuid
from datetime import datetime

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
    session,
    send_from_directory
)

from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    login_required,
    logout_user,
    current_user
)

from sqlalchemy import inspect, text
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash


# =========================================================
# APP CONFIGURATION
# =========================================================

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "streamsphere-development-key-change-later"
)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///streamsphere.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

app.config["UPLOAD_FOLDER"] = os.path.join(
    app.root_path,
    "uploads"
)

app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# =========================================================
# DATABASE MODELS
# =========================================================

class User(UserMixin, db.Model):

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )


class Video(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(
        db.String(200),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    filename = db.Column(
        db.String(255),
        nullable=False
    )

    uploaded_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    views = db.Column(
        db.Integer,
        default=0
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )


class Comment(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    content = db.Column(
        db.Text,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    video_id = db.Column(
        db.Integer,
        db.ForeignKey("video.id"),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    user = db.relationship(
        "User",
        foreign_keys=[user_id]
    )


class VideoReaction(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    video_id = db.Column(
        db.Integer,
        db.ForeignKey("video.id"),
        nullable=False
    )

    visitor_id = db.Column(
        db.String(100),
        nullable=True
    )

    reaction = db.Column(
        db.String(10),
        nullable=False
    )


# =========================================================
# DATABASE INITIALIZATION AND MIGRATIONS
# =========================================================

with app.app_context():

    db.create_all()

    inspector = inspect(db.engine)

    # VIDEO TABLE MIGRATION

    video_columns = [
        column["name"]
        for column in inspector.get_columns("video")
    ]

    if "views" not in video_columns:

        with db.engine.begin() as connection:

            connection.execute(
                text(
                    "ALTER TABLE video "
                    "ADD COLUMN views INTEGER DEFAULT 0"
                )
            )

    if "user_id" not in video_columns:

        with db.engine.begin() as connection:

            connection.execute(
                text(
                    "ALTER TABLE video "
                    "ADD COLUMN user_id INTEGER"
                )
            )


    # VIDEO REACTION TABLE MIGRATION

    reaction_columns = [
        column["name"]
        for column in inspector.get_columns("video_reaction")
    ]

    if "visitor_id" not in reaction_columns:

        with db.engine.begin() as connection:

            connection.execute(
                text(
                    "ALTER TABLE video_reaction "
                    "ADD COLUMN visitor_id VARCHAR(100)"
                )
            )

    if "reaction" not in reaction_columns:

        with db.engine.begin() as connection:

            connection.execute(
                text(
                    "ALTER TABLE video_reaction "
                    "ADD COLUMN reaction VARCHAR(10)"
                )
            )


# =========================================================
# USER LOGIN LOADER
# =========================================================

@login_manager.user_loader
def load_user(user_id):

    return db.session.get(User, int(user_id))


# =========================================================
# HOME PAGE
# =========================================================

@app.route("/")
def home():

    search_query = request.args.get("search", "").strip()

    if search_query:

        videos = Video.query.filter(
            Video.title.ilike(f"%{search_query}%")
            | Video.description.ilike(f"%{search_query}%")
        ).order_by(Video.uploaded_at.desc()).all()

    else:

        videos = Video.query.order_by(
            Video.uploaded_at.desc()
        ).all()


    video_reactions = {}

    video_comments = {}

    for video in videos:

        reactions = VideoReaction.query.filter_by(
            video_id=video.id
        ).all()

        video_reactions[video.id] = {
            "likes": sum(
                1 for reaction in reactions
                if reaction.reaction == "like"
            ),
            "dislikes": sum(
                1 for reaction in reactions
                if reaction.reaction == "dislike"
            )
        }

        video_comments[video.id] = Comment.query.filter_by(
            video_id=video.id
        ).order_by(
            Comment.created_at.desc()
        ).all()


    return render_template(
        "index.html",
        videos=videos,
        search_query=search_query,
        video_reactions=video_reactions,
        video_comments=video_comments
    )


# =========================================================
# VIDEO DETAIL PAGE
# =========================================================

@app.route("/video/<int:video_id>")
def video_detail(video_id):

    video = Video.query.get_or_404(video_id)

    comments = Comment.query.filter_by(
        video_id=video.id
    ).order_by(
        Comment.created_at.desc()
    ).all()

    reactions = VideoReaction.query.filter_by(
        video_id=video.id
    ).all()

    likes = sum(
        1 for reaction in reactions
        if reaction.reaction == "like"
    )

    dislikes = sum(
        1 for reaction in reactions
        if reaction.reaction == "dislike"
    )

    return render_template(
        "video_detail.html",
        video=video,
        comments=comments,
        likes=likes,
        dislikes=dislikes
    )


# =========================================================
# REGISTRATION
# =========================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:

        return redirect(url_for("home"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()

        email = request.form.get("email", "").strip().lower()

        password = request.form.get("password", "")

        if not name or not email or not password:

            flash("Please fill in all fields.")

            return redirect(url_for("register"))

        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:

            flash("Email already registered.")

            return redirect(url_for("register"))

        new_user = User(
            name=name,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(new_user)

        db.session.commit()

        flash("Registration successful. Please log in.")

        return redirect(url_for("login"))

    return render_template("register.html")


# =========================================================
# LOGIN
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:

        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()

        password = request.form.get("password", "")

        user = User.query.filter_by(
            email=email
        ).first()

        if user and check_password_hash(
            user.password,
            password
        ):

            login_user(user)

            return redirect(url_for("home"))

        flash("Invalid email or password.")

    return render_template("login.html")


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
@login_required
def logout():

    logout_user()

    return redirect(url_for("home"))


# =========================================================
# UPLOAD VIDEO
# =========================================================

@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():

    allowed_extensions = {
        "mp4",
        "mov",
        "avi",
        "webm"
    }

    if request.method == "POST":

        title = request.form.get("title", "").strip()

        description = request.form.get(
            "description",
            ""
        ).strip()

        file = request.files.get("video")

        if not title or not file:

            flash("Title and video file are required.")

            return redirect(url_for("upload"))

        original_filename = secure_filename(
            file.filename or ""
        )

        if not original_filename:

            flash("Invalid filename.")

            return redirect(url_for("upload"))

        extension = original_filename.rsplit(
            ".",
            1
        )[-1].lower()

        if "." not in original_filename or extension not in allowed_extensions:

            flash("Unsupported video format.")

            return redirect(url_for("upload"))

        new_filename = (
            str(uuid.uuid4())
            + "."
            + extension
        )

        file.save(
            os.path.join(
                app.config["UPLOAD_FOLDER"],
                new_filename
            )
        )

        new_video = Video(
            title=title,
            description=description,
            filename=new_filename,
            user_id=current_user.id
        )

        db.session.add(new_video)

        db.session.commit()

        flash("Video uploaded successfully.")

        return redirect(url_for("home"))

    return render_template("upload.html")


# =========================================================
# MY VIDEOS
# =========================================================

@app.route("/my-videos")
@login_required
def my_videos():

    videos = Video.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Video.uploaded_at.desc()
    ).all()

    return render_template(
        "my_videos.html",
        videos=videos
    )


# =========================================================
# EDIT VIDEO
# =========================================================

@app.route("/edit-video/<int:video_id>", methods=["GET", "POST"])
@login_required
def edit_video(video_id):

    video = Video.query.get_or_404(video_id)

    if video.user_id != current_user.id:

        flash("You are not allowed to edit this video.")

        return redirect(url_for("my_videos"))

    if request.method == "POST":

        title = request.form.get("title", "").strip()

        description = request.form.get(
            "description",
            ""
        ).strip()

        if not title:

            flash("Video title cannot be empty.")

            return redirect(
                url_for("edit_video", video_id=video.id)
            )

        video.title = title

        video.description = description

        db.session.commit()

        flash("Video updated successfully.")

        return redirect(url_for("my_videos"))

    return render_template(
        "edit_video.html",
        video=video
    )


# =========================================================
# DELETE VIDEO
# =========================================================

@app.route("/delete-video/<int:video_id>", methods=["POST"])
@login_required
def delete_video(video_id):

    video = Video.query.get_or_404(video_id)

    if video.user_id != current_user.id:

        flash("You are not allowed to delete this video.")

        return redirect(url_for("my_videos"))

    comments = Comment.query.filter_by(
        video_id=video.id
    ).all()

    for comment in comments:

        db.session.delete(comment)

    reactions = VideoReaction.query.filter_by(
        video_id=video.id
    ).all()

    for reaction in reactions:

        db.session.delete(reaction)

    file_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        video.filename
    )

    if os.path.exists(file_path):

        os.remove(file_path)

    db.session.delete(video)

    db.session.commit()

    flash("Video deleted successfully.")

    return redirect(url_for("my_videos"))


# =========================================================
# COUNT VIDEO VIEWS
# =========================================================

@app.route("/videos/<int:video_id>/view", methods=["POST"])
def count_view(video_id):

    video = Video.query.get_or_404(video_id)

    video.views = (video.views or 0) + 1

    db.session.commit()

    return jsonify(
        views=video.views
    )


# =========================================================
# LIKE / DISLIKE
# =========================================================

@app.route("/videos/<int:video_id>/react", methods=["POST"])
def react_to_video(video_id):

    video = Video.query.get_or_404(video_id)

    data = request.get_json(silent=True) or {}

    reaction_type = data.get("reaction")

    if reaction_type not in ["like", "dislike"]:

        return jsonify(
            error="Invalid reaction."
        ), 400

    if "visitor_id" not in session:

        session["visitor_id"] = str(uuid.uuid4())

    visitor_id = session["visitor_id"]

    existing_reaction = VideoReaction.query.filter_by(
        video_id=video.id,
        visitor_id=visitor_id
    ).first()

    if existing_reaction:

        if existing_reaction.reaction == reaction_type:

            db.session.delete(existing_reaction)

        else:

            existing_reaction.reaction = reaction_type

    else:

        new_reaction = VideoReaction(
            video_id=video.id,
            visitor_id=visitor_id,
            reaction=reaction_type
        )

        db.session.add(new_reaction)

    db.session.commit()

    reactions = VideoReaction.query.filter_by(
        video_id=video.id
    ).all()

    likes = sum(
        1 for reaction in reactions
        if reaction.reaction == "like"
    )

    dislikes = sum(
        1 for reaction in reactions
        if reaction.reaction == "dislike"
    )

    return jsonify(
        likes=likes,
        dislikes=dislikes
    )


# =========================================================
# ADD COMMENT
# =========================================================

@app.route("/videos/<int:video_id>/comment", methods=["POST"])
@login_required
def add_comment(video_id):

    video = Video.query.get_or_404(video_id)

    content = request.form.get(
        "content",
        ""
    ).strip()

    if not content:

        flash("Comment cannot be empty.")

        return redirect(
            url_for("video_detail", video_id=video.id)
        )

    if len(content) > 2000:

        flash("Comment is too long.")

        return redirect(
            url_for("video_detail", video_id=video.id)
        )

    new_comment = Comment(
        content=content,
        video_id=video.id,
        user_id=current_user.id
    )

    db.session.add(new_comment)

    db.session.commit()

    flash("Comment posted.")

    return redirect(
        url_for("video_detail", video_id=video.id)
    )


# =========================================================
# DELETE COMMENT
# =========================================================

@app.route("/comments/<int:comment_id>/delete", methods=["POST"])
@login_required
def delete_comment(comment_id):

    comment = Comment.query.get_or_404(comment_id)

    video_id = comment.video_id

    if comment.user_id != current_user.id:

        flash("You are not allowed to delete this comment.")

        return redirect(
            url_for("video_detail", video_id=video_id)
        )

    db.session.delete(comment)

    db.session.commit()

    flash("Comment deleted.")

    return redirect(
        url_for("video_detail", video_id=video_id)
    )


# =========================================================
# SERVE VIDEO FILES
# =========================================================

@app.route("/uploads/<filename>")
def serve_video(filename):

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename
    )


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":
	
	app.run(host="0.0.0.0", port=5000, debug=False)
