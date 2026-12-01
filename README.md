# StreamSphere – Video Sharing Platform

## 1. Project Overview

StreamSphere is a web-based video-sharing platform developed using Python Flask. It allows registered users to upload, manage, view and interact with video content through a simple web interface.

The project demonstrates web application development, database integration, user authentication, media handling, version control and containerization.

## 2. Features

- User registration and login.
- Secure password hashing.
- Video uploads and playback.
- Video search functionality.
- Video views counter.
- Like and dislike reactions.
- Commenting system.
- Edit and delete uploaded videos.
- Personal video management.
- Individual video detail pages.
- Docker containerization.

## 3. Technologies Used

- Python
- Flask
- Flask-SQLAlchemy
- Flask-Login
- SQLite
- HTML
- CSS
- JavaScript
- Git and GitHub
- Docker

## 4. Project Structure

```text
StreamSphere/
│
├── app.py
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── .gitignore
├── README.md
│
├── instance/
├── uploads/
│
├── static/
│   └── css/
│       └── style.css
│
└── templates/
    ├── index.html
    ├── login.html
    ├── register.html
    ├── upload.html
    ├── my_videos.html
    ├── edit_video.html
    └── video_detail.html
```

## 5. Running Locally

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run the application:

```bash
python app.py
```

5. Open:

```text
http://127.0.0.1:5000
```

## 6. Running with Docker

Build the Docker image:

```bash
docker build -t streamsphere .
```

Run the container:

```bash
docker run -d --name streamsphere-app -p 5000:5000 -v streamsphere-uploads:/app/uploads -v streamsphere-instance:/app/instance streamsphere
```

Open:

```text
http://127.0.0.1:5000
```

## 7. Database and Media Storage

The application uses SQLite through Flask-SQLAlchemy for data persistence. Uploaded videos are stored in the uploads directory.

Docker volumes can be used to preserve uploaded media and database files between container restarts.

## 8. Version Control

Git was used for source code version control, while GitHub hosts the project repository.

## 9. Future Improvements

- Cloud-based video storage.
- Cloud database integration.
- Improved video streaming and delivery.
- Automated testing.
- Continuous integration and deployment.
- Performance monitoring and optimization.

## 10. Conclusion

StreamSphere demonstrates the development of a functional video-sharing web application using a Python-based technology stack. Docker provides a repeatable containerized environment, while Git and GitHub support source code management and collaboration.