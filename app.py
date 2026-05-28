# 1. Configuracion de Flask y BD    ← empezamos aquí´
from flask import Flask, jsonify, request, abort
from flask_sqlalchemy import SQLAlchemy
from datetime import date

# Crear la app
app = Flask(__name__)

# Conectar a PostgreSQL
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:1234@localhost:5432/prestamosdb'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Crear el objeto de BD
db = SQLAlchemy(app)


# 2. Modelos (Cliente, Prestamo)
class Cliente(db.Model):
    __tablename__ = 'clientes'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    rut = db.Column(db.String(12), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'nombre': self.nombre,
            'rut':    self.rut,  
            'email': self.email
        }

class Prestamo(db.Model):
    __tablename__ = 'prestamos'

    id           = db.Column(db.Integer, primary_key=True)
    cliente_id   = db.Column(db.Integer, db.ForeignKey('clientes.id'), nullable=False)
    monto        = db.Column(db.Float, nullable=False)
    tasa_interes = db.Column(db.Float, nullable=False)
    estado       = db.Column(db.String(20), default='PENDIENTE')
    fecha        = db.Column(db.Date, default=date.today)

    def to_dict(self):
        return {
            'id':           self.id,
            'cliente_id':   self.cliente_id,
            'monto':        self.monto,
            'tasa_interes': self.tasa_interes,
            'estado':       self.estado,
            'fecha':        str(self.fecha)
        }

# 3. Rutas (endpoints)
# ── RUTAS CLIENTES ────────────────────────────────────

# ── RUTAS CLIENTES ────────────────────────────────────

@app.route('/clientes', methods=['POST'])
def crear_cliente():
    data = request.get_json()

    cliente = Cliente(
        nombre = data['nombre'],
        rut    = data['rut'],
        email  = data['email']
    )

    db.session.add(cliente)
    db.session.commit()

    return jsonify(cliente.to_dict()), 201

# Flask → 2 líneas
@app.route('/clientes', methods=['GET'])
def obtener_clientes():
    return jsonify([c.to_dict() for c in Cliente.query.all()])

# ── RUTAS PRESTAMOS ───────────────────────────────────

@app.route('/prestamos', methods=['POST'])
def crear_prestamo():
    data = request.get_json()

    # Regla 1: cliente debe existir
    cliente = Cliente.query.get(data.get('cliente_id'))
    if not cliente:
        abort(404, description='Cliente no encontrado')

    # Regla 2: max 3 prestamos PENDIENTES
    pendientes = Prestamo.query.filter_by(
        cliente_id=data['cliente_id'],
        estado='PENDIENTE'
    ).count()
    if pendientes >= 3:
        abort(422, description='El cliente ya tiene 3 prestamos pendientes')

    # Regla 3: monto > 0
    if data.get('monto', 0) <= 0:
        abort(400, description='El monto debe ser mayor a 0')

    # Regla 4: tasa entre 0 y 50
    tasa = data.get('tasa_interes', -1)
    if tasa < 0 or tasa > 50:
        abort(400, description='La tasa debe estar entre 0 y 50')

    prestamo = Prestamo(
        cliente_id   = data['cliente_id'],
        monto        = data['monto'],
        tasa_interes = data['tasa_interes'],
        estado       = 'PENDIENTE'
    )

    db.session.add(prestamo)
    db.session.commit()

    return jsonify(prestamo.to_dict()), 201
# GET /prestamos/<id>
@app.route('/prestamos/<int:id>', methods=['GET'])
def obtener_prestamo(id):
    prestamo = Prestamo.query.get(id)
    if not prestamo:
        abort(404, description='Prestamo no encontrado')
    return jsonify(prestamo.to_dict())


# PUT /prestamos/<id>/estado
@app.route('/prestamos/<int:id>/estado', methods=['PUT'])
def cambiar_estado(id):
    prestamo = Prestamo.query.get(id)
    if not prestamo:
        abort(404, description='Prestamo no encontrado')

    if prestamo.estado != 'PENDIENTE':
        abort(400, description='Solo se pueden modificar prestamos PENDIENTES')

    nuevo_estado = request.get_json().get('nuevoEstado')
    if nuevo_estado not in ['APROBADO', 'RECHAZADO']:
        abort(400, description='Estado invalido. Usa APROBADO o RECHAZADO')

    prestamo.estado = nuevo_estado
    db.session.commit()
    return jsonify(prestamo.to_dict())


# GET /clientes/<id>/prestamos
@app.route('/clientes/<int:id>/prestamos', methods=['GET'])
def obtener_prestamos_cliente(id):
    cliente = Cliente.query.get(id)
    if not cliente:
        abort(404, description='Cliente no encontrado')

    prestamos = Prestamo.query.filter_by(cliente_id=id).all()
    return jsonify([p.to_dict() for p in prestamos])

# 4. Manejo de errores

@app.errorhandler(400)
def bad_request(error):
    return jsonify({'error': str(error)}), 400

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Recurso no encontrado'}), 404

# Arrancar
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=8080)