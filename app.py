# MultipleFiles/app.py
# app.py (corregido)
# Aplicación Flask para TaekwonData - Versión corregida y funcional
# - Usa el patrón Application Factory
# - Maneja autenticación con Flask-Login
# - Correcciones en consultas de análisis para evitar alias con tildes
# - Eliminación segura de relaciones en tablas de asociación
# - Mejoras en la gestión de imágenes y videos para el foro y eventos.

from flask import Flask, render_template, request, redirect, url_for, flash, abort, Response
from config import SQLALCHEMY_DATABASE_URI, SECRET_KEY
from models import db, User, Evento, event_attendees, ForumPost
from werkzeug.security import generate_password_hash, check_password_hash
from forms import RegistrationForm, LoginForm, EventForm, ForumPostForm
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from sqlalchemy.exc import IntegrityError
from sqlalchemy import text, func, Date, cast
import re
from datetime import datetime


def create_app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = SQLALCHEMY_DATABASE_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = SECRET_KEY
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # Límite de 16MB para subida de archivos

    # Inicializar extensiones
    db.init_app(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'login'
    login_manager.login_message = "Por favor, inicia sesión para acceder a esta página."

    @login_manager.user_loader
    def load_user(user_id):
        # Corrección: Usar db.session.get() para obtener un usuario por ID, es más eficiente.
        # Se envuelve en try-except para manejar posibles errores de conversión a int.
        try:
            return db.session.get(User, int(user_id))
        except Exception:
            return None

    @app.context_processor
    def inject_datetime():
        # Permite usar `datetime` directamente en las plantillas Jinja
        return {'datetime': datetime}

    # Crear tablas si no existen
    with app.app_context():
        db.create_all()

    # ------------------ RUTAS ------------------
    @app.route('/')
    def index():
        # Obtiene los 3 eventos más próximos para mostrar en la página de inicio
        eventos = Evento.query.order_by(Evento.fecha_inicio).limit(3).all()
        return render_template('index.html', eventos=eventos)

    @app.route('/registrar/', methods=['GET', 'POST'])
    def registrar():
        form = RegistrationForm()
        if form.validate_on_submit():
            try:
                # Determina el grado y si es admin basado en el rol seleccionado
                grado_data = form.grado.data if form.rol.data == 'Estudiante' else None
                is_admin_data = (form.rol.data == 'Docente')

                nuevo_usuario = User(
                    nombre=form.nombre.data,
                    apellido=form.apellido.data,
                    edad=form.edad.data,
                    rol=form.rol.data,
                    grado=grado_data,
                    fecha_inscripcion=form.fecha_inscripcion.data,
                    email=form.email.data,
                    password=generate_password_hash(form.password.data),
                    is_admin=is_admin_data
                )
                db.session.add(nuevo_usuario)
                db.session.commit()
                flash('\u2705 ¡Usuario registrado exitosamente!', 'success')
                return redirect(url_for('login'))
            except IntegrityError:
                db.session.rollback()
                flash('El correo electrónico ya está registrado. Por favor, usa otro.', 'error')
            except Exception as e:
                db.session.rollback()
                app.logger.exception('Error registrando usuario')
                flash(f'Error al registrar el usuario: {str(e)}', 'error')
        else:
            if request.method == 'POST':
                # Log de errores del formulario para depuración
                app.logger.debug('Errores en formulario de registro: %s', form.errors)
        return render_template('registro.html', form=form)

    @app.route('/login/', methods=['GET', 'POST'])
    def login():
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data).first()
            if not user or not check_password_hash(user.password, form.password.data):
                flash('Correo o contraseña incorrectos', 'error')
            else:
                login_user(user, remember=form.remember.data)
                flash('Inicio de sesión exitoso', 'success')
                return redirect(url_for('index'))
        return render_template('login.html', form=form)

    @app.route('/logout/')
    @login_required
    def logout():
        logout_user()
        flash('Has cerrado sesi\u00f3n', 'info')
        return redirect(url_for('index'))

    @app.route('/eventos/')
    def eventos():
        # Obtiene todos los eventos ordenados por fecha de inicio
        eventos = Evento.query.order_by(Evento.fecha_inicio).all()
        return render_template('eventos.html', eventos=eventos)

    @app.route('/eventos/crear/', methods=['GET', 'POST'])
    @login_required
    def crear_evento():
        # Restringe el acceso solo a administradores
        if not getattr(current_user, 'is_admin', False):
            flash('No tienes permisos para crear eventos.', 'error')
            abort(403)

        form = EventForm()
        if form.validate_on_submit():
            imagen_data = None
            imagen_mimetype = None
            # Procesa la imagen si se ha subido una
            if form.imagen.data:
                imagen_data = form.imagen.data.read()
                imagen_mimetype = form.imagen.data.mimetype

            try:
                nuevo_evento = Evento(
                    titulo=form.titulo.data,
                    descripcion=form.descripcion.data,
                    fecha_inicio=form.fecha_inicio.data,
                    fecha_fin=form.fecha_fin.data,
                    ubicacion=form.ubicacion.data,
                    organizador_id=current_user.id,
                    imagen_data=imagen_data,
                    imagen_mimetype=imagen_mimetype
                )
                db.session.add(nuevo_evento)
                db.session.commit()
                flash('\u2705 ¡Evento creado exitosamente!', 'success')
                return redirect(url_for('eventos'))
            except Exception as e:
                db.session.rollback()
                app.logger.exception('Error creando evento')
                flash(f'Error al crear el evento: {str(e)}', 'error')
        else:
            if request.method == 'POST':
                app.logger.debug('Errores en formulario de evento: %s', form.errors)
                if 'imagen' in form.errors:
                    flash(f"Error en la imagen: {', '.join(form.errors['imagen'])}", 'error')
        return render_template('crear_evento.html', form=form)

    @app.route('/eventos/registrar/<int:event_id>/', methods=['POST'])
    @login_required
    def registrar_evento(event_id):
        evento = Evento.query.get_or_404(event_id)

        # Verificar existencia del usuario actual
        user_exists = db.session.get(User, current_user.id)
        if not user_exists:
            flash('Tu cuenta de usuario no existe. Por favor, contacta al administrador.', 'error')
            return redirect(url_for('eventos'))

        if current_user in evento.attendees:
            flash('Ya est\u00e1s registrado en este evento.', 'info')
        else:
            try:
                evento.attendees.append(current_user)
                db.session.commit()
                flash(f'\u2705 Te has registrado exitosamente al evento "{evento.titulo}"!', 'success')
            except Exception as e:
                db.session.rollback()
                app.logger.exception('Error registrando usuario a evento')
                flash(f'Error al registrarse al evento: {str(e)}', 'error')
        return redirect(url_for('eventos'))

    @app.route('/eventos/eliminar/<int:event_id>/', methods=['POST'])
    @login_required
    def eliminar_evento(event_id):
        # Restringe el acceso solo a administradores
        if not getattr(current_user, 'is_admin', False):
            flash('No tienes permisos para eliminar eventos.', 'error')
            abort(403)

        evento = Evento.query.get_or_404(event_id)
        try:
            # Eliminar asociaciones de forma segura y luego el evento
            # Esto es crucial para evitar errores de clave foránea en la tabla de asociación
            evento.attendees.clear() # Desvincula todos los asistentes
            db.session.delete(evento)
            db.session.commit()
            flash(f'\u2705 Evento "{evento.titulo}" eliminado exitosamente.', 'success')
        except Exception as e:
            db.session.rollback()
            app.logger.exception('Error eliminando evento')
            flash(f'Error al eliminar el evento: {str(e)}', 'error')
        return redirect(url_for('eventos'))

    @app.route('/soporte-pagos/')
    def soporte_pagos():
        return render_template('soporte_pagos.html')

    @app.route('/olvide-contrasena/', methods=['GET', 'POST'])
    def olvide_contrasena():
        # Se usa LoginForm solo para obtener el campo de email, no para autenticar
        form = LoginForm()
        if request.method == 'POST':
            email = request.form.get('email')
            user = User.query.filter_by(email=email).first()
            # En una aplicación real, aquí se enviaría un correo electrónico
            # con un token para restablecer la contraseña.
            flash('Si tu correo electr\u00f3nico est\u00e1 registrado, recibir\u00e1s un enlace para restablecer tu contrase\u00f1a.', 'info')
            return redirect(url_for('login'))
        return render_template('olvide_contrasena.html', form=form)

    @app.route('/eventos/imagen/<int:event_id>/')
    def evento_imagen(event_id):
        evento = Evento.query.get_or_404(event_id)
        # Sirve la imagen binaria almacenada en la base de datos
        if getattr(evento, 'imagen_data', None) and getattr(evento, 'imagen_mimetype', None):
            return Response(evento.imagen_data, mimetype=evento.imagen_mimetype)
        return Response('No image available', status=404)

    @app.route('/club-info/')
    def club_info():
        return render_template('club_info.html')

    @app.route('/foro/')
    def foro():
        # Obtiene todas las publicaciones del foro ordenadas por fecha de creación descendente
        posts = ForumPost.query.order_by(ForumPost.fecha_creacion.desc()).all()
        return render_template('forum.html', posts=posts)

    @app.route('/foro/crear/', methods=['GET', 'POST'])
    @login_required
    def crear_post():
        # Restringe el acceso solo a administradores
        if not getattr(current_user, 'is_admin', False):
            flash('No tienes permisos para crear publicaciones en el foro.', 'error')
            abort(403)

        form = ForumPostForm()
        if form.validate_on_submit():
            imagen_data = None
            imagen_mimetype = None
            # Procesa la imagen si se ha subido una
            if form.imagen.data:
                imagen_data = form.imagen.data.read()
                imagen_mimetype = form.imagen.data.mimetype

            video_id = None
            # Extrae el ID de video de YouTube si se proporciona una URL
            if form.video_url.data:
                youtube_regex = (
                    r'(https?://)?(www\.)?'
                    r'(youtube|youtu|youtube-nocookie)\.(com|be)/'
                    r'(watch\?v=|embed/|v/|.+\?v=)?([^&?]{11})'
                )
                match = re.match(youtube_regex, form.video_url.data)
                if match:
                    video_id = match.group(6)
                else:
                    flash('URL de video no v\u00e1lida. Solo se admiten URLs de YouTube.', 'error')
                    return render_template('crear_post.html', form=form)

            try:
                nuevo_post = ForumPost(
                    titulo=form.titulo.data,
                    contenido=form.contenido.data,
                    imagen_data=imagen_data,
                    imagen_mimetype=imagen_mimetype,
                    video_url=video_id,
                    autor_id=current_user.id
                )
                db.session.add(nuevo_post)
                db.session.commit()
                flash('\u2705 Publicaci\u00f3n del foro creada exitosamente!', 'success')
                return redirect(url_for('foro'))
            except Exception as e:
                db.session.rollback()
                app.logger.exception('Error creando publicaci\u00f3n en foro')
                flash(f'Error al crear la publicaci\u00f3n: {str(e)}', 'error')
        else:
            if request.method == 'POST':
                app.logger.debug('Errores en formulario de publicaci\u00f3n: %s', form.errors)
                if 'imagen' in form.errors:
                    flash(f"Error en la imagen: {', '.join(form.errors['imagen'])}", 'error')
                if 'video_url' in form.errors:
                    flash(f"Error en la URL del video: {', '.join(form.errors['video_url'])}", 'error')
        return render_template('crear_post.html', form=form)

    @app.route('/foro/eliminar/<int:post_id>/', methods=['POST'])
    @login_required
    def eliminar_post(post_id):
        # Restringe el acceso solo a administradores
        if not getattr(current_user, 'is_admin', False):
            flash('No tienes permisos para eliminar publicaciones del foro.', 'error')
            abort(403)

        post = ForumPost.query.get_or_404(post_id)
        try:
            db.session.delete(post)
            db.session.commit()
            flash(f'\u2705 Publicaci\u00f3n "{post.titulo}" eliminada exitosamente.', 'success')
        except Exception as e:
            db.session.rollback()
            app.logger.exception('Error eliminando publicaci\u00f3n del foro')
            flash(f'Error al eliminar la publicaci\u00f3n: {str(e)}', 'error')
        return redirect(url_for('foro'))

    @app.route('/foro/imagen/<int:post_id>/')
    def foro_imagen(post_id):
        post = ForumPost.query.get_or_404(post_id)
        # Sirve la imagen binaria almacenada en la base de datos para publicaciones del foro
        if getattr(post, 'imagen_data', None) and getattr(post, 'imagen_mimetype', None):
            return Response(post.imagen_data, mimetype=post.imagen_mimetype)
        return Response('No image available', status=404)

    @app.route('/analisis')
    @login_required
    def analisis():
        # Restringe el acceso solo a administradores
        if not getattr(current_user, 'is_admin', False):
            flash('Acceso restringido: Solo administradores', 'error')
            return redirect(url_for('index'))

        usuarios_por_evento = []
        eventos_por_fecha = []
        usuarios_activos = []
        usuarios_por_inscripcion = []
        error_message = None

        try:
            # Obtiene el tema actual para pasarlo a la plantilla (aunque Plotly.js lo maneja)
            theme = request.cookies.get('theme', 'dark')
            is_light_theme = (theme == 'light')

            # 1) Usuarios por Evento (incluir eventos sin asistentes)
            # Se usa OUTER JOIN y COALESCE para incluir eventos sin asistentes
            # y asegurar que el conteo sea 0 en lugar de NULL.
            asistentes_count = func.count(event_attendees.c.user_id)
            usuarios_por_evento_data = (
                db.session.query(
                    Evento.titulo.label('nombre_evento'),
                    func.coalesce(asistentes_count, 0).label('total_usuarios')
                )
                .outerjoin(event_attendees, Evento.id == event_attendees.c.event_id)
                .group_by(Evento.id, Evento.titulo)
                .order_by(Evento.titulo.asc())
                .all()
            )
            usuarios_por_evento = [
                {'nombre_evento': r.nombre_evento, 'total_usuarios': int(r.total_usuarios or 0)}
                for r in usuarios_por_evento_data
            ]

            # 2) Eventos por Fecha (agrupado por YYYY-MM) - compatible con Postgres y SQLite
            # Se añade un bloque try-except para manejar la diferencia
            # entre func.to_char (PostgreSQL) y func.strftime (SQLite).
            try:
                # Intenta usar to_char (PostgreSQL)
                mes_anio_expr = func.to_char(Evento.fecha_inicio, 'YYYY-MM').label('mes_anio')
                eventos_por_fecha_q = (
                    db.session.query(
                        mes_anio_expr,
                        func.count(Evento.id).label('total_eventos')
                    )
                    .group_by(mes_anio_expr)
                    .order_by(mes_anio_expr.asc())
                )
                eventos_por_fecha_data = eventos_por_fecha_q.all()
                app.logger.info("Usando func.to_char para eventos_por_fecha.")
            except Exception as e_pg:
                # Fallback para SQLite (o cualquier otra DB que no soporte to_char)
                app.logger.warning(f"func.to_char no soportado o falló: {e_pg}. Intentando con func.strftime.")
                mes_anio_expr = func.strftime('%Y-%m', Evento.fecha_inicio).label('mes_anio')
                eventos_por_fecha_data = (
                    db.session.query(
                        mes_anio_expr,
                        func.count(Evento.id).label('total_eventos')
                    )
                    .group_by(mes_anio_expr)
                    .order_by(mes_anio_expr.asc())
                    .all()
                )
                app.logger.info("Usando func.strftime para eventos_por_fecha.")

            eventos_por_fecha = [
                {'mes_anio': r.mes_anio, 'total_eventos': int(r.total_eventos)}
                for r in eventos_por_fecha_data
            ]

            # 3) TOP 20 Usuarios más activos (agrupar por ID para evitar homónimos)
            eventos_asistidos = func.count(event_attendees.c.event_id).label('eventos_asistidos')
            usuarios_activos_data = (
                db.session.query(
                    User.id.label('user_id'), # Incluir ID para asegurar unicidad en el GROUP BY
                    User.nombre.label('user_name'),
                    eventos_asistidos
                )
                .join(event_attendees, User.id == event_attendees.c.user_id)
                .group_by(User.id, User.nombre) # Agrupar por ID y nombre
                .order_by(eventos_asistidos.desc())
                .limit(20)
                .all()
            )
            usuarios_activos = [
                {'user_name': r.user_name, 'eventos_asistidos': int(r.eventos_asistidos)}
                for r in usuarios_activos_data
            ]

            # 4) Usuarios por Fecha de Inscripción (cast a Date)
            # Se usa cast(..., Date) para agrupar por día exacto de inscripción
            fecha_insc_expr = cast(User.fecha_inscripcion, Date).label('fecha_inscripcion')
            usuarios_por_inscripcion_data = (
                db.session.query(
                    fecha_insc_expr,
                    func.count(User.id).label('total_usuarios')
                )
                .group_by(fecha_insc_expr)
                .order_by(fecha_insc_expr.asc())
                .all()
            )
            usuarios_por_inscripcion = [
                {
                    # Formatea la fecha a string 'YYYY-MM-DD' para Plotly
                    'fecha_inscripcion': (r.fecha_inscripcion.strftime('%Y-%m-%d') if r.fecha_inscripcion is not None else None),
                    'total_usuarios': int(r.total_usuarios)
                }
                for r in usuarios_por_inscripcion_data
            ]

            # --- Depuración: Imprimir datos en la consola del servidor ---
            print("\n--- Datos para Gráficas ---")
            print("Usuarios por Evento:", usuarios_por_evento)
            print("Eventos por Fecha:", eventos_por_fecha)
            print("Usuarios Activos:", usuarios_activos)
            print("Usuarios por Inscripcion:", usuarios_por_inscripcion)
            print("---------------------------\n")

            return render_template('analisis.html',
                                   usuarios_por_evento=usuarios_por_evento,
                                   eventos_por_fecha=eventos_por_fecha,
                                   usuarios_activos=usuarios_activos,
                                   usuarios_por_inscripcion=usuarios_por_inscripcion,
                                   is_light_theme=is_light_theme,
                                   error_message=error_message)

        except Exception as e:
            # Captura cualquier error durante la generación de datos y lo muestra en la interfaz
            app.logger.exception('Error generando análisis')
            error_message = f'Error al cargar los datos de análisis: {str(e)}. Por favor, verifica la conexión a la base de datos y que haya datos disponibles.'
            flash(error_message, 'error')
            return render_template('analisis.html',
                                   usuarios_por_evento=[],
                                   eventos_por_fecha=[],
                                   usuarios_activos=[],
                                   usuarios_por_inscripcion=[],
                                   is_light_theme=(request.cookies.get('theme', 'dark') == 'light'),
                                   error_message=error_message)

    return app


# Bloque de ejecución principal
if __name__ == '__main__':
    app_instance = create_app()
    app_instance.run(debug=True)
