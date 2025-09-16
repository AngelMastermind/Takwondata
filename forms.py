# MultipleFiles/forms.py
# MultipleFiles/forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, IntegerField, DateField, SelectField, TextAreaField, DateTimeField, BooleanField, FileField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError, Optional, URL
from flask_wtf.file import FileAllowed
from datetime import date, datetime

# Validador para asegurar que la fecha no sea futura
def fecha_no_futura(form, field):
    if field.data and field.data > date.today():
        raise ValidationError("La fecha no puede ser posterior a hoy.")

class RegistrationForm(FlaskForm):
    nombre = StringField('Nombre', validators=[DataRequired(message="El nombre es obligatorio.")])
    apellido = StringField('Apellido', validators=[DataRequired(message="El apellido es obligatorio.")])
    edad = IntegerField('Edad', validators=[DataRequired(message="La edad es obligatoria.")])
    rol = SelectField('Rol', choices=[('Estudiante', 'Estudiante'), ('Padre', 'Padre'), ('Docente', 'Docente')], validators=[DataRequired(message="El rol es obligatorio.")])
    
    # El campo grado es opcional a menos que el rol sea 'Estudiante'
    grado = SelectField('Grado Escolar', choices=[
        ('', 'Selecciona un grado'), # Opción vacía para cuando no es estudiante
        ('Primero de Primaria', 'Primero de Primaria'),
        ('Segundo de Primaria', 'Segundo de Primaria'),
        ('Tercero de Primaria', 'Tercero de Primaria'),
        ('Cuarto de Primaria', 'Cuarto de Primaria'),
        ('Quinto de Primaria', 'Quinto de Primaria'),
        ('Sexto de Primaria', 'Sexto de Primaria'),
        ('Séptimo de Primaria', 'Séptimo de Primaria'),
        ('Octavo de Primaria', 'Octavo de Primaria'),
        ('Noveno de Primaria', 'Noveno de Primaria'),
        ('10 de Secundaria', '10 de Secundaria'),
        ('11 de Secundaria', '11 de Secundaria')
    ], validators=[Optional()]) # Usar Optional() para permitir que sea nulo si no es estudiante

    fecha_inscripcion = DateField('Fecha de Inscripción', validators=[DataRequired(message="La fecha de inscripción es obligatoria."), fecha_no_futura])
    email = StringField('Correo Electrónico', validators=[DataRequired(message="El correo electrónico es obligatorio."), Email(message="Introduce un correo electrónico válido.")])
    password = PasswordField('Contraseña', validators=[DataRequired(message="La contraseña es obligatoria."), Length(min=8, message="La contraseña debe tener al menos 8 caracteres."), EqualTo('confirm_password', message='Las contraseñas deben coincidir.')])
    confirm_password = PasswordField('Confirmar Contraseña', validators=[DataRequired(message="Confirma tu contraseña.")])

    def validate_email(self, field):
        # Importar User aquí, dentro del método para evitar importaciones circulares
        from models import User 
        if User.query.filter_by(email=field.data).first():
            raise ValidationError('El correo electrónico ya está registrado.')
    
    # Validar el campo grado condicionalmente
    def validate_grado(self, field):
        if self.rol.data == 'Estudiante' and not field.data:
            raise ValidationError('El grado escolar es obligatorio para los estudiantes.')


class LoginForm(FlaskForm):
    email = StringField('Correo Electrónico', validators=[DataRequired(message="El correo electrónico es obligatorio."), Email(message="Introduce un correo electrónico válido.")])
    password = PasswordField('Contraseña', validators=[DataRequired(message="La contraseña es obligatoria."), Length(min=8, message="La contraseña debe tener al menos 8 caracteres.")])
    remember = BooleanField('Recordarme')

class EventForm(FlaskForm):
    titulo = StringField('Título', validators=[DataRequired(message="El título es obligatorio.")])
    descripcion = TextAreaField('Descripción', validators=[DataRequired(message="La descripción es obligatoria.")])
    fecha_inicio = DateTimeField('Fecha de Inicio', format='%Y-%m-%dT%H:%M', validators=[DataRequired(message="La fecha de inicio es obligatoria.")], render_kw={'type': 'datetime-local'})
    fecha_fin = DateTimeField('Fecha de Fin', format='%Y-%m-%dT%H:%M', validators=[DataRequired(message="La fecha de fin es obligatoria.")], render_kw={'type': 'datetime-local'})
    ubicacion = StringField('Ubicación', validators=[DataRequired(message="La ubicación es obligatoria.")])
    imagen = FileField('Imagen del Evento', validators=[FileAllowed(['jpg', 'png', 'jpeg'], 'Solo se permiten imágenes JPG, JPEG y PNG.'), Optional()])

    def validate_fecha_inicio(self, field):
        if field.data:
            # Rango mínimo para SQL Server datetime, ajustado para compatibilidad general
            if field.data.year < 1753: 
                raise ValidationError('El año de la fecha de inicio no puede ser anterior a 1753.')

    def validate_fecha_fin(self, field):
        if field.data:
            # Rango mínimo para SQL Server datetime, ajustado para compatibilidad general
            if field.data.year < 1753: 
                raise ValidationError('La fecha de fin no puede ser anterior a 1753.')
            if self.fecha_inicio.data and field.data < self.fecha_inicio.data:
                raise ValidationError('La fecha de fin no puede ser anterior a la fecha de inicio.')

class ForumPostForm(FlaskForm):
    titulo = StringField('Título de la Publicación', validators=[DataRequired(message="El título es obligatorio."), Length(max=255, message="El título no puede exceder los 255 caracteres.")])
    contenido = TextAreaField('Contenido', validators=[DataRequired(message="El contenido es obligatorio.")])
    imagen = FileField('Imagen (opcional)', validators=[FileAllowed(['jpg', 'png', 'jpeg'], 'Solo se permiten imágenes JPG, JPEG y PNG.'), Optional()])
    video_url = StringField('URL de Video (opcional)', validators=[Optional(), URL(message='Por favor, introduce una URL de video válida.')])
