# MultipleFiles/models.py
# MultipleFiles/models.py
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Column, Integer, String, Date, Text, DateTime, Boolean, ForeignKey, Table, LargeBinary
from sqlalchemy.orm import relationship
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy() # Define db aquí, pero no lo inicialices con una app

# Tabla de asociación para relación muchos a muchos entre User y Evento (asistentes)
event_attendees = Table(
    'event_attendees',
    db.Model.metadata,
    Column('user_id', Integer, ForeignKey('users.id'), primary_key=True),
    Column('event_id', Integer, ForeignKey('eventos.id'), primary_key=True)
)

class User(db.Model, UserMixin):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    nombre = Column(String(100), nullable=False)
    apellido = Column(String(100), nullable=False)
    edad = Column(Integer, nullable=False)
    rol = Column(String(50), nullable=False, default='Estudiante')
    grado = Column(String(50), nullable=True) # Grado es nullable para roles que no son estudiantes
    fecha_inscripcion = Column(Date, nullable=False)
    email = Column(String(120), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=False) # Campo para identificar administradores

    # Relación con ForumPost: un usuario puede tener muchas publicaciones en el foro
    forum_posts = relationship('ForumPost', backref='autor', lazy=True)

    # Propiedades requeridas por Flask-Login
    @property
    def is_active(self):
        return True

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return str(self.id)

    def __repr__(self):
        return f'<Usuario(nombre="{self.nombre}", apellido="{self.apellido}")>'

class Evento(db.Model):
    __tablename__ = 'eventos'

    id = Column(Integer, primary_key=True)
    titulo = Column(String(200), nullable=False)
    descripcion = Column(Text, nullable=False)
    fecha_inicio = Column(DateTime, nullable=False)
    fecha_fin = Column(DateTime, nullable=False)
    ubicacion = Column(String(200), nullable=False)
    organizador_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    # Relación con User: un evento tiene un organizador
    organizador = relationship('User', backref='eventos_organizados')

    # Relación muchos a muchos con User a través de la tabla de asociación event_attendees
    attendees = relationship('User', secondary=event_attendees, backref='events_attending')

    imagen_data = Column(LargeBinary, nullable=True) # Para almacenar la imagen en formato binario
    imagen_mimetype = Column(String(50), nullable=True) # Para almacenar el tipo MIME de la imagen

    def __repr__(self):
        return f'<Evento(titulo="{self.titulo}")>'

class ForumPost(db.Model):
    __tablename__ = 'forum_posts'

    id = Column(Integer, primary_key=True)
    titulo = Column(String(255), nullable=False)
    contenido = Column(Text, nullable=False)
    imagen_data = Column(LargeBinary, nullable=True) # Para almacenar la imagen en formato binario
    imagen_mimetype = Column(String(50), nullable=True) # Para almacenar el tipo MIME de la imagen
    video_url = Column(String(255), nullable=True) # Para almacenar el ID o URL de un video (ej. YouTube)
    fecha_creacion = Column(DateTime, nullable=False, default=datetime.now)
    autor_id = Column(Integer, ForeignKey('users.id'), nullable=False) # Clave foránea al usuario autor

    def __repr__(self):
        return f'<ForumPost(titulo="{self.titulo}", autor_id="{self.autor_id}")>'
