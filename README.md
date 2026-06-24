# Hesabdar - Personal accounting
**Overview** 
this is a hand made program personal accounting program with django and postgres database 
you can add assets of your own that could change unit value and you could track your transactions like income/expense and ...



**Setup**
for this project you require python > 3.10 , pip and postgresql
make sure to make a database in your postgres called the hesabdar_db
then you could follow the instructions noted down here :
```
git clone https://github.com/aryan-zargar/Hesabdar.git
# in hesabdar folder : 
pip install -r requirements.txt
# change the postgres database credentials in settings.py line 57 and 58
py manage.py makemigrations
py manage.py migrate 
py manage.py runserver
```
and you are done !!

make sure to note out things you think would make the app better and share them with me to upgrade this app . 

> *this program will allways  be free - LTS open source software*
