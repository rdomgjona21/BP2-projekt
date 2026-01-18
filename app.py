from flask import Flask, render_template, request, redirect
import psycopg2
from datetime import datetime, timedelta

app = Flask(__name__)

# -------------------------------------------------
# KONEKCIJA NA BAZU
# -------------------------------------------------
def get_connection():
    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        database="rdomgjona21",
        user="rdomgjona21",
        password="Nedrijesigaca15"
    )
    cur = conn.cursor()
    cur.execute("SET search_path TO projekt;")
    cur.close()
    return conn


# -------------------------------------------------
# POČETNA
# -------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


# =================================================
# STUDENTI
# =================================================
@app.route("/studenti")
def studenti():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT student_id, ime_prezime, email, datum_rodenja
        FROM student
        ORDER BY ime_prezime
    """)
    studenti = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("studenti.html", studenti=studenti)


@app.route("/student/dodaj", methods=["POST"])
def dodaj_studenta():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO student (ime_prezime, email, datum_rodenja)
        VALUES (%s, %s, %s)
    """, (
        request.form["ime_prezime"],
        request.form["email"],
        request.form["datum_rodenja"]
    ))
    conn.commit()
    cur.close()
    conn.close()
    return redirect("/studenti")


@app.route("/student/<int:id>/azuriraj", methods=["POST"])
def azuriraj_studenta(id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE student
        SET ime_prezime=%s, email=%s, datum_rodenja=%s
        WHERE student_id=%s
    """, (
        request.form["ime_prezime"],
        request.form["email"],
        request.form["datum_rodenja"],
        id
    ))
    conn.commit()
    cur.close()
    conn.close()
    return redirect("/studenti")


@app.route("/student/<int:id>/obrisi", methods=["POST"])
def obrisi_studenta(id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM student WHERE student_id=%s", (id,))
    conn.commit()
    cur.close()
    conn.close()
    return redirect("/studenti")

# =================================================
# NASTAVNICI
# =================================================
@app.route("/nastavnici")
def nastavnici():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT nastavnik_id, ime_prezime, titula
        FROM nastavnik
        ORDER BY ime_prezime
    """)
    nastavnici = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("nastavnici.html", nastavnici=nastavnici)

@app.route("/nastavnik/dodaj", methods=["POST"])
def dodaj_nastavnika():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO nastavnik (ime_prezime, titula)
        VALUES (%s, %s)
    """, (
        request.form["ime"],
        request.form["titula"]
    ))

    conn.commit()
    cur.close()
    conn.close()

    return redirect("/nastavnici")
@app.route("/nastavnik/<int:id>/azuriraj", methods=["POST"])
def azuriraj_nastavnika(id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE nastavnik
        SET ime_prezime = %s,
            titula = %s
        WHERE nastavnik_id = %s
    """, (
        request.form["ime"],
        request.form["titula"],
        id
    ))

    conn.commit()
    cur.close()
    conn.close()

    return redirect("/nastavnici")

# =================================================
# KOLEGIJI – PREGLED
# =================================================
@app.route("/kolegiji")
def kolegiji():
    conn = get_connection()
    cur = conn.cursor()

    # KOLEGIJI + NAZIV STUDIJA
    cur.execute("""
    SELECT k.kolegij_id,k.naziv_kolegija,k.ects,s.naziv_studija,s.studij_id,COALESCE(STRING_AGG(kp.naziv_kolegija, ', ' ORDER BY kp.naziv_kolegija),'—') AS preduvjeti
    FROM kolegij k
    JOIN studij s ON k.studij_id = s.studij_id
    LEFT JOIN kolegij_preduvjet p ON k.kolegij_id = p.kolegij_id
    LEFT JOIN kolegij kp ON p.preduvjet_kolegij_id = kp.kolegij_id
    GROUP BY k.kolegij_id, s.naziv_studija, s.studij_id
    ORDER BY k.naziv_kolegija
    """)
    kolegiji = cur.fetchall()

    # SVI STUDIJI (za select)
    cur.execute("""
        SELECT studij_id, naziv_studija
        FROM studij
        ORDER BY naziv_studija
    """)
    studiji = cur.fetchall()

    # SVI KOLEGIJI (za preduvjete)
    cur.execute("""
        SELECT kolegij_id, naziv_kolegija
        FROM kolegij
        ORDER BY naziv_kolegija
    """)
    svi_kolegiji = cur.fetchall()

    # Fetch existing prerequisites mapping
    cur.execute("""
        SELECT kolegij_id, preduvjet_kolegij_id
        FROM kolegij_preduvjet
    """)
    mapa_preduvjeta = {}
    for k_id, p_id in cur.fetchall():
        mapa_preduvjeta.setdefault(k_id, []).append(p_id)

    # TEK SAD zatvaramo
    cur.close()
    conn.close()

    return render_template(
        "kolegiji.html",
        kolegiji=kolegiji,
        studiji=studiji,
        svi_kolegiji=svi_kolegiji,
        mapa_preduvjeta=mapa_preduvjeta
    )
@app.route("/kolegij/<int:id>/azuriraj", methods=["POST"])
def azuriraj_kolegij(id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE kolegij
        SET naziv_kolegija = %s,
            ects = %s,
            studij_id = %s
        WHERE kolegij_id = %s
    """, (
        request.form["naziv_kolegija"],
        request.form["ects"],
        request.form["studij_id"],
        id
    ))

    conn.commit()
    cur.close()
    conn.close()

    return redirect("/kolegiji")

# Route to update prerequisites for a course
@app.route("/kolegij/<int:id>/preduvjeti", methods=["POST"])
def azuriraj_preduvjete(id):
    conn = get_connection()
    cur = conn.cursor()

    novi_preduvjeti = request.form.getlist("preduvjeti[]")

    try:
        cur.execute("""
            DELETE FROM kolegij_preduvjet
            WHERE kolegij_id = %s
        """, (id,))

        for p in novi_preduvjeti:
            if int(p) != id:
                cur.execute("""
                    INSERT INTO kolegij_preduvjet (kolegij_id, preduvjet_kolegij_id)
                    VALUES (%s, %s)
                """, (id, p))

        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()

    return redirect("/kolegiji")

@app.route("/kolegij/dodaj", methods=["POST"])
def dodaj_kolegij():
    conn = get_connection()
    cur = conn.cursor()

    naziv = request.form["naziv_kolegija"]
    ects = request.form["ects"]
    studij_id = request.form["studij_id"]
    preduvjeti = request.form.getlist("preduvjeti[]")

    try:
        # 1️⃣ dodaj kolegij
        cur.execute("""
            INSERT INTO kolegij (naziv_kolegija, ects, studij_id)
            VALUES (%s, %s, %s)
            RETURNING kolegij_id
        """, (naziv, ects, studij_id))

        kolegij_id = cur.fetchone()[0]

        # 2️⃣ dodaj preduvjete
        for p in preduvjeti:
            if int(p) != kolegij_id:  # dodatna sigurnost
                cur.execute("""
                    INSERT INTO kolegij_preduvjet (kolegij_id, preduvjet_kolegij_id)
                    VALUES (%s, %s)
                """, (kolegij_id, p))

        conn.commit()

    except Exception as e:
        conn.rollback()
        return f"Greška pri dodavanju kolegija: {e}"

    finally:
        cur.close()
        conn.close()

    return redirect("/kolegiji")

# =================================================
# STUDIJI
# =================================================
@app.route("/studiji")
def studiji():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT studij_id, naziv_studija, razina
        FROM studij
        ORDER BY naziv_studija
    """)
    studiji = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("studiji.html", studiji=studiji)


@app.route("/studij/dodaj", methods=["POST"])
def dodaj_studij():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO studij (naziv_studija, razina)
        VALUES (%s, %s)
    """, (request.form["naziv_studija"], request.form["razina"]))
    conn.commit()
    cur.close()
    conn.close()
    return redirect("/studiji")


@app.route("/studij/<int:id>/obrisi", methods=["POST"])
def obrisi_studij(id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM studij WHERE studij_id=%s", (id,))
    conn.commit()
    cur.close()
    conn.close()
    return redirect("/studiji")

@app.route("/studij/<int:id>/azuriraj", methods=["POST"])
def azuriraj_studij(id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE studij
        SET naziv_studija = %s,
            razina = %s
        WHERE studij_id = %s
    """, (
        request.form["naziv_studija"],
        request.form["razina"],
        id
    ))

    conn.commit()
    cur.close()
    conn.close()

    return redirect("/studiji")


# =================================================
# UPIS STUDENTA NA STUDIJ
# =================================================
@app.route("/upis-studenta", methods=["GET", "POST"])
def upis_studenta():
    conn = get_connection()
    cur = conn.cursor()

    if request.method == "POST":
        try:
            cur.execute("""
                INSERT INTO upis_studenta (student_id, studij_id, akademska_godina)
                VALUES (%s, %s, %s)
            """, (
                request.form["student_id"],
                request.form["studij_id"],
                request.form["akademska_godina"]
            ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            print(e)

    cur.execute("SELECT student_id, ime_prezime FROM student ORDER BY ime_prezime")
    studenti = cur.fetchall()

    cur.execute("SELECT studij_id, naziv_studija FROM studij ORDER BY naziv_studija")
    studiji = cur.fetchall()

    cur.execute("""
        SELECT s.ime_prezime, st.naziv_studija, u.akademska_godina
        FROM upis_studenta u
        JOIN student s ON u.student_id = s.student_id
        JOIN studij st ON u.studij_id = st.studij_id
        ORDER BY u.akademska_godina DESC
    """)
    upisi = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "upis_studenta.html",
        studenti=studenti,
        studiji=studiji,
        upisi=upisi
    )


# =================================================
# UPIS NA KOLEGIJ
# =================================================
@app.route("/upis-kolegija", methods=["GET", "POST"])
def upis_kolegija():
    conn = get_connection()
    cur = conn.cursor()

    if request.method == "POST":
        try:
            cur.execute("""
                INSERT INTO student_kolegij (student_id, kolegij_id, akademska_godina)
                VALUES (%s, %s, %s)
            """, (
                request.form["student_id"],
                request.form["kolegij_id"],
                request.form["akademska_godina"]
            ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            return f"Greška pri upisu kolegija: {e}"

    cur.execute("SELECT student_id, ime_prezime FROM student ORDER BY ime_prezime")
    studenti = cur.fetchall()

    cur.execute("SELECT kolegij_id, naziv_kolegija FROM kolegij ORDER BY naziv_kolegija")
    kolegiji = cur.fetchall()

    cur.execute("""
        SELECT s.ime_prezime, k.naziv_kolegija, sk.akademska_godina
        FROM student_kolegij sk
        JOIN student s ON sk.student_id = s.student_id
        JOIN kolegij k ON sk.kolegij_id = k.kolegij_id
        ORDER BY sk.akademska_godina DESC
    """)
    upisi = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "upis_kolegija.html",
        studenti=studenti,
        kolegiji=kolegiji,
        upisi=upisi
    )


# =================================================
# PRIJAVA ISPITA (PO ROKU)
# =================================================
@app.route("/prijava-ispita", methods=["GET", "POST"])
def prijava_ispita():
    conn = get_connection()
    cur = conn.cursor()

    if request.method == "POST":
        try:
            cur.execute("""
                INSERT INTO prijava_ispita (student_id, rok_id, datum_prijave)
                VALUES (%s, %s, CURRENT_DATE)
            """, (
                request.form["student_id"],
                request.form["rok_id"]
            ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            return f"Greška pri prijavi ispita: {e}"

    cur.execute("SELECT student_id, ime_prezime FROM student ORDER BY ime_prezime")
    studenti = cur.fetchall()

    cur.execute("""
        SELECT r.rok_id,k.naziv_kolegija,i.tip_ispita,r.datum,r.vrijeme,r.zgrada
        FROM rok r
        JOIN ispit i ON r.ispit_id = i.ispit_id
        JOIN kolegij k ON i.kolegij_id = k.kolegij_id
        ORDER BY r.datum DESC
    """)
    rokovi = cur.fetchall()

    cur.execute("""
        SELECT s.ime_prezime, k.naziv_kolegija, i.tip_ispita, r.datum, p.datum_prijave
        FROM prijava_ispita p
        JOIN student s ON p.student_id = s.student_id
        JOIN rok r ON p.rok_id = r.rok_id
        JOIN ispit i ON r.ispit_id = i.ispit_id
        JOIN kolegij k ON i.kolegij_id = k.kolegij_id
        ORDER BY p.datum_prijave DESC
    """)
    prijave = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "prijava_ispita.html",
        studenti=studenti,
        rokovi=rokovi,
        prijave=prijave
    )
@app.route("/upis-ispita", methods=["GET", "POST"])
def upis_ispita():
    conn = get_connection()
    cur = conn.cursor()

    # -------------------------
    # POST – UPIS ISPITA + ROKA
    # -------------------------
    if request.method == "POST":
        kolegij_id = request.form["kolegij_id"]
        tip_ispita = request.form["tip_ispita"]
        datum = request.form["datum"]        # YYYY-MM-DD
        vrijeme = request.form["vrijeme"]    # HH:MM
        zgrada = request.form["zgrada"]

        # automatski: prijava_do = dan ranije u 23:59
        datum_obj = datetime.strptime(datum, "%Y-%m-%d")
        prijava_do = (datum_obj - timedelta(days=1)).strftime("%Y-%m-%d 23:59")

        try:
            # 1️⃣ ISPlT
            cur.execute("""
                INSERT INTO ispit (kolegij_id, tip_ispita)
                VALUES (%s, %s)
                RETURNING ispit_id
            """, (kolegij_id, tip_ispita))
            ispit_id = cur.fetchone()[0]

            # 2️⃣ ROK
            cur.execute("""
                INSERT INTO rok (ispit_id, datum, vrijeme, zgrada, prijava_do)
                VALUES (%s, %s, %s, %s, %s)
            """, (ispit_id, datum, vrijeme, zgrada, prijava_do))

            conn.commit()
        except Exception as e:
            conn.rollback()
            cur.close()
            conn.close()
            return f"Greška pri upisu ispita: {e}"

    # -------------------------
    # PODACI ZA FORMU
    # -------------------------
    cur.execute("""
        SELECT kolegij_id, naziv_kolegija
        FROM kolegij
        ORDER BY naziv_kolegija
    """)
    kolegiji = cur.fetchall()

    # -------------------------
    # ISPIS POSTOJEĆIH ISPITA
    # -------------------------
    cur.execute("""
        SELECT k.naziv_kolegija,i.tip_ispita,r.datum,r.vrijeme,r.zgrada,r.prijava_do
        FROM ispit i
        JOIN kolegij k ON i.kolegij_id = k.kolegij_id
        JOIN rok r ON r.ispit_id = i.ispit_id
        ORDER BY r.datum DESC
    """)
    ispiti = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "upis_ispita.html",
        kolegiji=kolegiji,
        ispiti=ispiti
    )
@app.route("/izlazak-na-ispit", methods=["GET", "POST"])
def izlazak_na_ispit():
    conn = get_connection()
    cur = conn.cursor()

    # ----------------
    # POST – UNOS REZULTATA
    # ----------------
    if request.method == "POST":
        prijava_id = request.form["prijava_id"]
        ocjena = request.form["ocjena"]
        status = request.form["status"]

        try:
            cur.execute("""
                SELECT rok_id
                FROM prijava_ispita
                WHERE prijava_id = %s
            """, (prijava_id,))
            rok_id = cur.fetchone()[0]

            cur.execute("""
                INSERT INTO izlazak_na_ispit (rok_id, prijava_id, ocjena, status)
                VALUES (%s, %s, %s, %s)
            """, (rok_id, prijava_id, ocjena, status))

            conn.commit()
        except Exception as e:
            conn.rollback()
            return f"Greška pri unosu izlaska na ispit: {e}"

    # ----------------
    # PODACI ZA FORMU
    # ----------------
    cur.execute("""
        SELECT p.prijava_id,r.rok_id,s.ime_prezime,k.naziv_kolegija,i.tip_ispita,r.datum
        FROM prijava_ispita p
        JOIN student s ON p.student_id = s.student_id
        JOIN rok r ON p.rok_id = r.rok_id
        JOIN ispit i ON r.ispit_id = i.ispit_id
        JOIN kolegij k ON i.kolegij_id = k.kolegij_id
        ORDER BY r.datum DESC
    """)
    prijave = cur.fetchall()

    # ----------------
    # ISPIS IZLAZAKA
    # ----------------
    cur.execute("""
        SELECT s.ime_prezime,k.naziv_kolegija,i.tip_ispita,r.datum,e.ocjena,e.status
        FROM izlazak_na_ispit e
        JOIN prijava_ispita p ON e.prijava_id = p.prijava_id
        JOIN student s ON p.student_id = s.student_id
        JOIN rok r ON e.rok_id = r.rok_id
        JOIN ispit i ON r.ispit_id = i.ispit_id
        JOIN kolegij k ON i.kolegij_id = k.kolegij_id
        ORDER BY r.datum DESC
    """)
    izlazci = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "izlazak_na_ispit.html",
        prijave=prijave,
        izlazci=izlazci
    )
# Nastavnik
@app.route("/upis-nastavnika", methods=["GET", "POST"])
def upis_nastavnika():
    conn = get_connection()
    cur = conn.cursor()

    # ----------------
    # POST – UPIS
    # ----------------
    if request.method == "POST":
        try:
            cur.execute("""
                INSERT INTO nastavnik_kolegij (nastavnik_id, kolegij_id, uloga)
                VALUES (%s, %s, %s)
            """, (
                request.form["nastavnik_id"],
                request.form["kolegij_id"],
                request.form["uloga"]
            ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            return f"Greška pri upisu nastavnika na kolegij: {e}"

    # ----------------
    # PODACI ZA FORMU
    # ----------------
    cur.execute("""
        SELECT nastavnik_id, ime_prezime
        FROM nastavnik
        ORDER BY ime_prezime
    """)
    nastavnici = cur.fetchall()

    cur.execute("""
        SELECT kolegij_id, naziv_kolegija
        FROM kolegij
        ORDER BY naziv_kolegija
    """)
    kolegiji = cur.fetchall()

    # ----------------
    # ISPIS UPISA
    # ----------------
    cur.execute("""
        SELECT n.ime_prezime,k.naziv_kolegija,nk.uloga
        FROM nastavnik_kolegij nk
        JOIN nastavnik n ON nk.nastavnik_id = n.nastavnik_id
        JOIN kolegij k ON nk.kolegij_id = k.kolegij_id
        ORDER BY k.naziv_kolegija
    """)
    upisi = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "upis_nastavnika.html",
        nastavnici=nastavnici,
        kolegiji=kolegiji,
        upisi=upisi
    )
@app.route("/nastavnik/<int:id>/obrisi", methods=["POST"])
def obrisi_nastavnika(id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM nastavnik WHERE nastavnik_id=%s", (id,))
    conn.commit()
    cur.close()
    conn.close()
    return redirect("/nastavnici")

@app.route("/studiji/update/<int:id>", methods=["POST"])
def update_studij(id):
    naziv = request.form["naziv"]
    razina = request.form["razina"]
    return redirect("/studiji")

if __name__ == "__main__":
    app.run(debug=True)