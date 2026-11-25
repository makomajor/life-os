import getpass
from .auth import set_password
from .store import DATA

def main():
    print('Life OS · lokales Passwort einrichten')
    if (DATA/'auth.json').exists():
        print('Achtung: Ein neues Passwort meldet vorhandene Sitzungen ab und erneuert den lokalen MCP-Schlüssel.')
    a=getpass.getpass('Passwort (mindestens 10 Zeichen): ')
    b=getpass.getpass('Passwort wiederholen: ')
    if a!=b:raise SystemExit('Passwörter stimmen nicht überein.')
    try:set_password(a)
    except ValueError as e:raise SystemExit(str(e))
    print('Lokaler Zugang eingerichtet. Kein E-Mail-Konto erforderlich.')
if __name__=='__main__':main()
