from flask import Flask, request, redirect, url_for, render_template, flash, session, make_response
from flask import send_file
from otp import genotp
from cmail import send_mail
from stoken import endata, dndata
from mysql.connector import connection
from dotenv import load_dotenv
from openpyxl import Workbook
import re
import os
import io

# LOAD ENV

load_dotenv()

# DATABASE

db_user = os.getenv('DB_USER', 'flaskuser')
db_host = os.getenv('DB_HOST', 'localhost')
db_password = os.getenv('DB_PASSWORD')
db_database = os.getenv('DB_DATABASE', 'snm2728db')

mydb = connection.MySQLConnection(
    user=db_user,
    host=db_host,
    password=db_password,
    database=db_database
)

# FLASK APP

app = Flask(__name__)

app.secret_key = 'code678'

# HOME

@app.route('/')
def index():

    return render_template('welcome.html')

# REGISTER

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        username = request.form['username']

        useremail = request.form['useremail']

        userpassword = request.form['userpassword']

        userphone_no = request.form['userphone_no']

        try:

            cursor = mydb.cursor(buffered=True)

            cursor.execute(
                'select count(useremail) from userdata where useremail=%s',
                [useremail]
            )

            count_email = cursor.fetchone()

            cursor.close()

        except Exception as e:

            print(e)

            flash('Could not verify email')

            return redirect(url_for('register'))

        else:

            if count_email[0] == 0:

                generated_otp = genotp()

                userdata = {
                    'username': username,
                    'useremail': useremail,
                    'userpassword': userpassword,
                    'user_phone': userphone_no,
                    'generated_otp': generated_otp
                }

                subject = 'OTP Verification'

                body = f'Hello {username}, OTP: {generated_otp}'

                send_mail(
                    to=useremail,
                    subject=subject,
                    body=body
                )

                flash('OTP sent successfully')

                return redirect(
                    url_for(
                        'otpverify',
                        server_data=endata(userdata)
                    )
                )

            else:

                flash('Email already exists')

                return redirect(url_for('register'))

    return render_template('register.html')

# OTP VERIFY

@app.route('/otpverify/<server_data>', methods=['GET', 'POST'])
def otpverify(server_data):

    if request.method == 'POST':

        userotp = request.form['otp']

        d_data = dndata(server_data)

        if d_data['generated_otp'] == userotp:

            try:

                cursor = mydb.cursor(buffered=True)

                cursor.execute(
                    '''
                    insert into userdata(
                        username,
                        useremail,
                        userpassword,
                        userphone
                    )
                    values(%s,%s,%s,%s)
                    ''',
                    [
                        d_data['username'],
                        d_data['useremail'],
                        d_data['userpassword'],
                        d_data['user_phone']
                    ]
                )

                mydb.commit()

                cursor.close()

                flash('Registration successful')

                return redirect(url_for('login'))

            except Exception as e:

                print(e)

                flash('Database Error')

                return redirect(url_for('register'))

        else:

            flash('Wrong OTP')

            return redirect(
                url_for(
                    'otpverify',
                    server_data=server_data
                )
            )

    return render_template('otpverfiy.html')

# LOGIN

@app.route('/login', methods=['GET', 'POST'])
def login():

    if session.get('user'):

        return redirect(url_for('dashboard'))

    if request.method == 'POST':

        useremail = request.form['useremail']

        userpassword = request.form['userpassword']

        cursor = mydb.cursor(buffered=True)

        cursor.execute(
            '''
            select userpassword
            from userdata
            where useremail=%s
            ''',
            [useremail]
        )

        data = cursor.fetchone()

        cursor.close()

        if data:

            if data[0] == userpassword:

                username = useremail.split('@')[0]

                session['name'] = username

                session['user'] = useremail

                flash('Login successful')

                return redirect(url_for('dashboard'))

            else:

                flash('Wrong password')

                return redirect(url_for('login'))

        else:

            flash('Email not found')

            return redirect(url_for('login'))

    return render_template('login.html')

# DASHBOARD

@app.route('/dashboard')
def dashboard():

    if not session.get('user'):

        flash('Please login first')

        return redirect(url_for('login'))

    return render_template('dashboard.html')

# LOGOUT

@app.route('/logout')
def logout():

    session.pop('user')

    session.pop('name')

    flash('Logout successful')

    return redirect(url_for('login'))

# ADD NOTES
@app.route('/addnotes', methods=['GET', 'POST'])
def addnotes():

    if not session.get('user'):

        flash('Please login first')

        return redirect(url_for('login'))

    if request.method == 'POST':

        title = request.form['title']

        description = request.form['description']

        try:

            cursor = mydb.cursor(buffered=True)

            # Get logged in user id

            cursor.execute(
                '''
                select userid
                from userdata
                where useremail=%s
                ''',
                [session.get('user')]
            )

            user_id = cursor.fetchone()

            # Insert note

            cursor.execute(
                '''
                insert into notesdata(
                    userid,
                    notestitle,
                    notes_description
                )
                values(%s,%s,%s)
                ''',
                [
                    user_id[0],
                    title,
                    description
                ]
            )

            mydb.commit()

            cursor.close()

            flash('Note added successfully')

            return redirect(url_for('viewallnotes'))

        except Exception as e:

            print(e)

            flash('Could not add note')

            return redirect(url_for('addnotes'))

    return render_template('addnotes.html')

# VIEW NOTES

@app.route('/viewallnotes')
def viewallnotes():

    if not session.get('user'):

        flash('Please login first')

        return redirect(url_for('login'))

    try:

        cursor = mydb.cursor(buffered=True)

        # get current user id

        cursor.execute(
            '''
            select userid
            from userdata
            where useremail=%s
            ''',
            [session.get('user')]
        )

        user_id = cursor.fetchone()

        # fetch notes

        cursor.execute(
            '''
            select notesid,
                   notestitle,
                   notes_description
            from notesdata
            where userid=%s
            ''',
            [user_id[0]]
        )

        notes = cursor.fetchall()

        cursor.close()

        return render_template(
            'viewallnotes.html',
            notes=notes
        )

    except Exception as e:

        print(e)

        flash(str(e))

        return redirect(url_for('dashboard'))
# UPDATE NOTES

@app.route('/updatenote/<int:notesid>', methods=['GET', 'POST'])
def updatenote(notesid):

    if not session.get('user'):

        flash('Please login first')

        return redirect(url_for('login'))

    cursor = mydb.cursor(buffered=True)

    if request.method == 'POST':

        title = request.form['title']

        description = request.form['description']

        cursor.execute(
            '''
            update notesdata
            set notestitle=%s,
                notes_description=%s
            where notesid=%s
            ''',
            [title, description, notesid]
        )

        mydb.commit()

        cursor.close()

        flash('Note updated successfully')

        return redirect(url_for('viewallnotes'))

    cursor.execute(
        '''
        select notestitle,
               notes_description
        from notesdata
        where notesid=%s
        ''',
        [notesid]
    )

    note = cursor.fetchone()

    cursor.close()

    return render_template(
        'updatenotes.html',
        note=note
    )

# DELETE NOTES

@app.route('/deletenote/<int:notesid>')
def deletenote(notesid):

    try:

        cursor = mydb.cursor(buffered=True)

        cursor.execute(
            '''
            delete from notesdata
            where notesid=%s
            ''',
            [notesid]
        )

        mydb.commit()

        cursor.close()

        flash('Note deleted successfully')

    except Exception as e:

        print(e)

        flash(str(e))

    return redirect(url_for('viewallnotes'))

# DOWNLOAD EXCEL

@app.route('/getexceldata')
def getexceldata():

    try:

        cursor = mydb.cursor(buffered=True)

        cursor.execute(
            '''
            select userid
            from userdata
            where useremail=%s
            ''',
            [session.get('user')]
        )

        user_id = cursor.fetchone()

        cursor.execute(
            '''
            select notesid,
                   notestitle,
                   notes_description
            from notesdata
            where userid=%s
            ''',
            [user_id[0]]
        )

        notes = cursor.fetchall()

        wb = Workbook()

        ws = wb.active

        ws.title = 'My Notes'

        ws.append([
            'Note ID',
            'Title',
            'Description'
        ])

        for note in notes:

            ws.append(note)

        filepath = 'notes.xlsx'

        wb.save(filepath)

        cursor.close()

        return send_file(
            filepath,
            as_attachment=True
        )

    except Exception as e:

        print(e)

        flash(str(e))

        return redirect(url_for('viewallnotes'))

# UPLOAD FILE

@app.route('/uploadfile', methods=['GET', 'POST'])
def uploadfile():

    if not session.get('user'):

        flash('Please login first')

        return redirect(url_for('login'))

    if request.method == 'POST':

        try:

            filecontent = request.files['filedata']

            fname = filecontent.filename

            fdata = filecontent.read()

            cursor = mydb.cursor(buffered=True)

            cursor.execute(
                '''
                select user_id
                from userdata
                where useremail=%s
                ''',
                [session.get('user')]
            )

            user_id = cursor.fetchone()

            cursor.execute(
                '''
                insert into filedata(
                    filename,
                    filedata,
                    userid
                )
                values(%s,%s,%s)
                ''',
                [
                    fname,
                    fdata,
                    user_id[0]
                ]
            )

            mydb.commit()

            cursor.close()

            flash('File uploaded successfully')

        except Exception as e:

            print(e)

            flash(str(e))

    return render_template('uploadfile.html')

# VIEW ALL FILES

@app.route('/viewallfiles')
def viewallfiles():

    if not session.get('user'):

        flash('Please login first')

        return redirect(url_for('login'))

    try:

        cursor = mydb.cursor(buffered=True)

        cursor.execute(
            '''
            select userid
            from userdata
            where useremail=%s
            ''',
            [session.get('user')]
        )

        user_id = cursor.fetchone()

        cursor.execute(
            '''
            select fileid,
                   filename
            from filedata
            where userid=%s
            ''',
            [user_id[0]]
        )

        files = cursor.fetchall()

        cursor.close()

        return render_template(
            'viewallfiles.html',
            files=files
        )

    except Exception as e:

        print(e)

        flash(str(e))

        return redirect(url_for('dashboard'))

# DOWNLOAD FILE

@app.route('/downloadfile/<int:fileid>')
def downloadfile(fileid):

    try:

        cursor = mydb.cursor(buffered=True)

        cursor.execute(
            '''
            select filename,
                   filedata
            from filedata
            where fileid=%s
            ''',
            [fileid]
        )

        file = cursor.fetchone()

        cursor.close()

        if file:

            return send_file(
                io.BytesIO(file[1]),
                download_name=file[0],
                as_attachment=True
            )

    except Exception as e:

        print(e)

        flash(str(e))

    return redirect(url_for('viewallfiles'))

# UPDATE FILE

@app.route('/updatefile/<int:fileid>', methods=['GET', 'POST'])
def updatefile(fileid):

    if not session.get('user'):

        flash('Please login first')

        return redirect(url_for('login'))

    try:

        cursor = mydb.cursor(buffered=True)

        if request.method == 'POST':

            filecontent = request.files['filedata']

            fname = filecontent.filename

            fdata = filecontent.read()

            cursor.execute(
                '''
                update filedata
                set filename=%s,
                    filedata=%s
                where fileid=%s
                ''',
                [fname, fdata, fileid]
            )

            mydb.commit()

            cursor.close()

            flash('File updated successfully')

            return redirect(url_for('viewallfiles'))

        return render_template(
            'updatefile.html',
            fileid=fileid
        )

    except Exception as e:

        print(e)

        flash(str(e))

        return redirect(url_for('viewallfiles'))

# DELETE FILE

@app.route('/deletefile/<int:fileid>')
def deletefile(fileid):

    try:

        cursor = mydb.cursor(buffered=True)

        cursor.execute(
            '''
            delete from filedata
            where fileid=%s
            ''',
            [fileid]
        )

        mydb.commit()

        cursor.close()

        flash('File deleted successfully')

    except Exception as e:

        print(e)

        flash(str(e))

    return redirect(url_for('viewallfiles'))

@app.route('/search', methods=['POST'])
def search():

    if not session.get('user'):

        flash('Please login first')

        return redirect(url_for('login'))

    try:

        searchdata = request.form['sdata']

        cursor = mydb.cursor(buffered=True)

        # Get logged in user id

        cursor.execute(
            '''
            select userid
            from userdata
            where useremail=%s
            ''',
            [session.get('user')]
        )

        user_id = cursor.fetchone()

        # Search notes

        cursor.execute(
            '''
            select notesid,
                   notestitle,
                   notes_description
            from notesdata
            where userid=%s
            and (
                notestitle like %s
                or notes_description like %s
            )
            ''',
            [
                user_id[0],
                '%' + searchdata + '%',
                '%' + searchdata + '%'
            ]
        )

        notes = cursor.fetchall()

        cursor.close()

        if notes:

            return render_template(
                'viewallnotes.html',
                notes=notes
            )

        else:

            flash('No notes found')

            return redirect(url_for('viewallnotes'))

    except Exception as e:

        print(e)

        flash('Search failed')

        return redirect(url_for('dashboard'))

# RUN APP
if __name__ == '__main__':

    app.run(debug=True)