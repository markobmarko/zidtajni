from flask import Flask, render_template, request, jsonify, redirect
from datetime import datetime
import sqlite3
import uuid

app = Flask(__name__)

# --- PODEŠAVANJE BAZE PODATAKA ---
def init_db():
    conn = sqlite3.connect('tajne.db')
    c = conn.cursor()
    # Tabela za ispovesti
    c.execute('''
        CREATE TABLE IF NOT EXISTS ispovesti (
            id TEXT PRIMARY KEY,
            tekst TEXT NOT NULL,
            lajkovi INTEGER DEFAULT 0,
            dislajkovi INTEGER DEFAULT 0,
            datum TEXT NOT NULL
        )
    ''')
    # NOVA TABELA: Tabela za komentare (povezana preko ispovest_id)
    c.execute('''
        CREATE TABLE IF NOT EXISTS komentari (
            id TEXT PRIMARY KEY,
            ispovest_id TEXT NOT NULL,
            tekst TEXT NOT NULL,
            datum TEXT NOT NULL,
            FOREIGN KEY (ispovest_id) REFERENCES ispovesti (id)
        )
    ''')
    conn.commit()
    conn.close()

init_db()

def get_db():
    conn = sqlite3.connect('tajne.db')
    conn.row_factory = sqlite3.Row 
    return conn

# --- RUTE ---
@app.route('/', methods=['GET', 'POST'])
def pocetna():
    if request.method == 'POST':
        nova_poruka = request.form.get('tekst_ispovesti')
        if nova_poruka:
            id_poruke = str(uuid.uuid4())
            datum_objave = datetime.now().strftime("%d.%m.%Y u %H:%M")
            
            conn = get_db()
            conn.execute('INSERT INTO ispovesti (id, tekst, lajkovi, dislajkovi, datum) VALUES (?, ?, ?, ?, ?)',
                         (id_poruke, nova_poruka, 0, 0, datum_objave))
            conn.commit()
            conn.close()
            
        return redirect('/')
    
    conn = get_db()
    # Uzimamo ispovesti i broj komentara za svaku (pomoću LEFT JOIN)
    ispovesti_db = conn.execute('''
        SELECT i.*, COUNT(k.id) as broj_komentara 
        FROM ispovesti i 
        LEFT JOIN komentari k ON i.id = k.ispovest_id 
        GROUP BY i.id 
        ORDER BY i.rowid DESC LIMIT 5
    ''').fetchall()
    conn.close()
    
    sve_ispovesti = [dict(red) for red in ispovesti_db]
    return render_template('index.html', sve_ispovesti=sve_ispovesti)

@app.route('/ucitaj-jos')
def ucitaj_jos():
    offset = int(request.args.get('offset', 0))
    limit = int(request.args.get('limit', 5))
    
    conn = get_db()
    ispovesti_db = conn.execute('''
        SELECT i.*, COUNT(k.id) as broj_komentara 
        FROM ispovesti i 
        LEFT JOIN komentari k ON i.id = k.ispovest_id 
        GROUP BY i.id 
        ORDER BY i.rowid DESC LIMIT ? OFFSET ?
    ''', (limit, offset)).fetchall()
    conn.close()
    
    sledeci_paket = [dict(red) for red in ispovesti_db]
    return jsonify(sledeci_paket)

# RUTA ZA UČITAVANJE KOMENTARA
@app.route('/komentari/<ispovest_id>', methods=['GET'])
def uzmi_komentare(ispovest_id):
    conn = get_db()
    komentari_db = conn.execute('SELECT * FROM komentari WHERE ispovest_id = ? ORDER BY rowid ASC', (ispovest_id,)).fetchall()
    conn.close()
    return jsonify([dict(k) for k in komentari_db])

# RUTA ZA DODAVANJE KOMENTARA
@app.route('/komentari/<ispovest_id>', methods=['POST'])
def dodaj_komentar(ispovest_id):
    tekst = request.json.get('tekst')
    if not tekst:
        return jsonify({"status": "greska"}), 400
        
    komentar_id = str(uuid.uuid4())
    datum_komentara = datetime.now().strftime("%d.%m.%Y u %H:%M")
    
    conn = get_db()
    conn.execute('INSERT INTO komentari (id, ispovest_id, tekst, datum) VALUES (?, ?, ?, ?)',
                 (komentar_id, ispovest_id, tekst, datum_komentara))
    conn.commit()
    conn.close()
    
    return jsonify({"status": "uspeh", "id": komentar_id, "tekst": tekst, "datum": datum_komentara})

@app.route('/lajk/<id>', methods=['POST'])
def lajkuj(id):
    conn = get_db()
    conn.execute('UPDATE ispovesti SET lajkovi = lajkovi + 1 WHERE id = ?', (id,))
    conn.commit()
    nova_vrednost = conn.execute('SELECT lajkovi FROM ispovesti WHERE id = ?', (id,)).fetchone()[0]
    conn.close()
    return jsonify({"status": "uspeh", "nova_vrednost": nova_vrednost})

@app.route('/dislajk/<id>', methods=['POST'])
def dislajkuj(id):
    conn = get_db()
    conn.execute('UPDATE ispovesti SET dislajkovi = dislajkovi + 1 WHERE id = ?', (id,))
    conn.commit()
    nova_vrednost = conn.execute('SELECT dislajkovi FROM ispovesti WHERE id = ?', (id,)).fetchone()[0]
    conn.close()
    return jsonify({"status": "uspeh", "nova_vrednost": nova_vrednost})

if __name__ == '__main__':
    app.run(debug=True)