import sys
import sqlite3
from PyQt5.QtWidgets import QApplication, QWidget, QPushButton, QLabel, QLCDNumber, QTableWidgetItem, QTableWidget, \
    QMessageBox
from PyQt5.QtCore import QPoint, QTimer
from PyQt5 import QtGui, QtWidgets, QtCore
from random import randint


class Vec:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def __add__(self, other):
        return Vec(self.x + other.x, self.y + other.y)

    def set(self, x, y):
        self.x = x
        self.y = y

    def rotate(self, deg):
        if deg == 90:
            self.x, self.y = self.y, -self.x
            return

        if deg == -90:
            self.x, self.y = -self.y, self.x
            return
        self(self.x * cos(deg) - self.y * sin(deg),
             self.x * sin(deg) + self.y * cos(deg))

    def __eq__(self, other):
        return self.x == other.x and self.y == other.y

    def __call__(self, x, y):
        self.x = x
        self.y = y


ofsetx = 10
ofsety = 10
btnsizx = 20
btnsizy = 20
xsiz = 10
ysiz = 10
ylabeloffset = 1
xlabeloffset = 7

inactiontime = 60

instrumentFlagOffset = Vec(-10, 25)
instrumentShowelOffset = Vec(15, 25)
globalmapoffset = Vec(0, 20)

circlevecs = [Vec(0, 1), Vec(1, 1), Vec(1, 0), Vec(1, -1), Vec(0, -1),
             Vec(-1, -1), Vec(-1, 0), Vec(-1, 1)]
quadvects = [Vec(0, 1), Vec(1, 0), Vec(0, -1), Vec(-1, 0)]


class contain:
    def __init__(self):
        self.typ = 'eror'

    def sethost(self, obj):
        self.host = obj

    def show(self, main):
        pass


class empty(contain):
    def __init__(self):
        super().__init__()
        self.typ = 'empty'
        self.mines = 0

    def show(self, main):
        if self.host.flagged:
            main.FlagDig(self.host)
            self.host.flagged = False
        if self.host.opend:
            return
        self.host.opend = True

        self.host.btn.setEnabled(False)
        if self.mines == 0:
            self.host.btn.setText('')
            return

        self.host.btn.setText(str(self.mines))


class mine(contain):
    def __init__(self):
        super().__init__()
        self.typ = 'mine'

    def show(self, main):
        if self.host.opend:
            return
        self.host.opend = True
        self.host.btn.setEnabled(False)
        self.host.btn.setText('X')


class cell:
    def __init__(self, x, y, c=None):
        self.x = x
        self.y = y
        self.mined = False
        self.nearmins = 0
        self.opend = False
        if c == None:
            c = empty()
        self.setcontain(c)
        self.btn = None
        self.lbl = None
        self.flagged = False

    def initbtn(self, main):
        self.btn = QPushButton(main)
        self.btn.clicked.connect(main.buttonattacher(self.x, self.y))
        self.btn.move(ofsetx + btnsizx * self.x + globalmapoffset.x,
                      ofsety + btnsizy * self.y + globalmapoffset.y)
        self.btn.resize(btnsizx, btnsizy)
        self.btn.show()
        self.btn.lower()

    def setcontain(self, contain):
        self.contains = contain
        self.contains.sethost(self)

    def setFlagBool(self, set):
        if set:
            self.flagged = True
            self.btn.setText(chr(16))
        else:
            self.flagged = False
            self.btn.setText('')

    def deleter(self):
        if self.btn == None:
            return
        self.btn.deleteLater()
        if self.lbl == None:
            return
        self.lbl.deleteLater()


class bigcell(cell):
    def __init__(self, x, y, c=None):
        super().__init__(x, y, c=c)
        self.positions = []

    def initbtn(self, main, t=0):
        self.btn = QPushButton(main)
        self.btn.clicked.connect(main.buttonattacher(self.x, self.y))
        self.btn.move(ofsetx + btnsizx * self.x + globalmapoffset.x,
                      ofsety + btnsizy * (self.y - 1) + globalmapoffset.y)
        if t == 0:
            self.btn.resize(btnsizx * 2, btnsizy * 2)
        self.btn.show()
        self.btn.lower()


class Project(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def createfield(self):
        self.map = [[None] * xsiz for i in range(ysiz)]

    def buttonevent(self, x, y):
        if not self.ingame:
            return
        self.selectedcell = self.map[y][x]

        self.instrumentPos = self.map[y][x].btn.pos()
        self.setinstrumentsPos()
        self.instrumentsWiev(True)

    def dig(self):
        self.lastmovment = self.time
        print('dig', self.selectedcell.x, self.selectedcell.y)
        if self.firstStep:
            self.firstStep = False
            self.GameStart()
        if not self.ingame:
            return
        self.instrumentsWiev(False)
        if self.selectedcell.contains.typ == 'mine':
            self.GameOver()

        if self.selectedcell.contains.typ == 'empty':
            self.selectedcell.contains.show(self)
            if self.selectedcell.contains.mines == 0:
                mas = []
                mas.append(Vec(self.selectedcell.x, self.selectedcell.y))
                while len(mas) > 0:
                    id = mas.pop()
                    for i in circlevecs:
                        if not (0 <= id.y + i.y < ysiz and 0 <= id.x + i.x < xsiz):
                            continue
                        if self.map[id.y + i.y][id.x + i.x].opend:
                            continue
                        if self.map[id.y + i.y][id.x + i.x].contains.typ != 'empty':
                            continue
                        self.map[id.y + i.y][id.x + i.x].contains.show(self)
                        if self.map[id.y + i.y][id.x + i.x].contains.mines == 0:
                            mas.append(Vec(id.x + i.x, id.y + i.y))

    def ubdateGameFinish(self):  # вызывается при действиях с флагом
        # print('flags', self.flagsPlaced, self.flagstrueplaced)
        if self.minescount == self.flagsPlaced == self.flagstrueplaced:
            print('win')
            self.mathtTimer.stop()
            self.ingame = False
            self.winbtn.show()
            self.wintext.show()

            for i in self.map:
                for j in i:
                    if j.flagged == False and j.opend == False:
                        j.contains.show(self)
            if self.user == '':
                self.hint.show()
                return
            if self.newUser:
                self.newUser = False
                self.cur.execute(
                    f"""INSERT INTO records(Name, value, password) VALUES('{self.user}', {self.time}, '{self.userPassword}')""")
                self.userrecord = self.time
            else:

                result = self.cur.execute(f"""SELECT value FROM records WHERE Name = '{self.user}'""").fetchone()
                print(result)
                if result[0] > self.time:
                    self.cur.execute(f"""UPDATE records SET value = {self.time} WHERE name = '{self.user}'""")
                    self.userrecord = self.time
            self.con.commit()
            self.userrecordLabel.setText('ваш рекорд: ' + str(self.userrecord))

    def FlagDig(self, dig):
        self.flagsPlaced -= 1
        self.ubdateGameFinish()

    def setFlag(self):
        self.lastmovment = self.time
        if self.firstStep:
            self.firstStep = False
            self.GameStart()
        if not self.ingame:
            return
        self.instrumentsWiev(False)
        if self.map[self.selectedcell.y][self.selectedcell.x].opend:
            return
        if self.selectedcell.flagged:
            self.selectedcell.setFlagBool(False)
            self.flagsPlaced -= 1
            if self.selectedcell.contains.typ == 'mine':
                self.flagstrueplaced -= 1
            self.ubdateGameFinish()
            return

        self.selectedcell.setFlagBool(True)
        self.flagsPlaced += 1
        if self.selectedcell.contains.typ == 'mine':
            self.flagstrueplaced += 1
        self.ubdateGameFinish()

    def buttonattacher(self, x, y):
        def btn():
            self.buttonevent(x, y)

        return btn

    def GameOver(self):
        print('GameOver')
        for i in self.map:
            for j in i:
                j.contains.show(self)
        self.mathtTimer.stop()
        self.winbtn.show()
        self.ingame = False

    def GameStart(self):
        print('GameStart')
        self.mathtTimer.start(1000)
        self.time = 0

    def initbttns(self):
        for y in range(ysiz):
            for x in range(xsiz):
                if self.map[y][x] is None:
                    self.map[y][x] = cell(x, y)
                    self.map[y][x].initbtn(self)

    def createbigcels(self):
        attempt = 0
        created = 0
        while attempt < self.bigcells * 2 and created < self.bigcells:
            attempt += 1
            x = randint(0, xsiz - 1)
            y = randint(0, ysiz - 1)
            a = 0
            if a == 0:
                posits = [Vec(0, 0), Vec(0, -1), Vec(1, 0), Vec(1, -1)]
            elif a == 1:
                continue
            else:
                continue

            for i in posits:
                if not (0 <= x + i.x < xsiz and 0 <= y + i.y < ysiz):
                    break
                if type(self.map[y + i.y][x + i.x]) is not cell:
                    break
            else:
                created += 1
                c = bigcell(x, y)
                for i in posits:
                    self.map[y + i.y][x + i.x].deleter()
                    self.map[y + i.y][x + i.x] = None
                    self.map[y + i.y][x + i.x] = c
                if a == 0:
                    posits = [Vec(x, y), Vec(x, y - 1), Vec(x + 1, y), Vec(x + 1, y - 1)]
                c.posits = posits
                c.initbtn(self, a)

    def loadliderboard(self):
        try:
            result = self.cur.execute("""SELECT Name, value FROM records ORDER BY value""").fetchmany(5)
        except:
            print('table not found, creating table')
            self.cur.execute("""CREATE TABLE records(Name TEXT , value INT, password TEXT ) """)
            return

        if len(result) != 0:
            print('load reults')
            self.table.show()
            self.table.clear()
            for i in range(len(result)):
                # print(result[i])
                item = QTableWidgetItem(result[i][0])

                item.setFlags(QtCore.Qt.ItemIsEnabled | QtCore.Qt.NoItemFlags)

                self.table.setItem(i, 0, item)

                item = QTableWidgetItem(str(result[i][1]))

                item.setFlags(QtCore.Qt.ItemIsEnabled | QtCore.Qt.NoItemFlags)

                self.table.setItem(i, 1, item)
            self.table.setHorizontalHeaderLabels(["имя", "счет"])

    def regist(self):
        while True:
            name, ok = QtWidgets.QInputDialog.getText(self, 'регистрация', 'введите имя')
            if not ok:
                return
            result = self.cur.execute(f"""SELECT Name FROM records WHERE Name = '{name}'""").fetchall()
            if len(result) == 0:
                while True:
                    password, ok = QtWidgets.QInputDialog.getText(self, 'регистрация', 'придумайте пароль')
                    if not ok:
                        return
                    if len(password) < 5:
                        QMessageBox.warning(self, 'Ошибка', 'пароль слишком короткий')
                        continue
                    self.user = name
                    self.userPassword = password
                    self.userLabel.setText(self.user)
                    self.userLabel.show()
                    self.newUser = True
                    return

    def login(self):
        while True:
            name, ok = QtWidgets.QInputDialog.getText(self, 'вход', 'введите имя')
            if ok:
                result = []
                try:
                    result = self.cur.execute(
                        f"""SELECT Name, password, value FROM records WHERE Name = '{name}'""").fetchone()

                except:
                    pass
                if result == None or len(result) == 0:
                    QMessageBox.warning(self, 'eror', 'ничего не найдено')
                else:
                    password, ok = QtWidgets.QInputDialog.getText(self, 'вход', 'введите пароль')
                    if not ok:
                        return

                    if password == result[1]:
                        self.user = result[0]
                        self.userPassword = result[1]
                        self.userLabel.setText(self.user)
                        self.userLabel.show()
                        self.userrecord = result[2]
                        self.userrecordLabel.setText(('ваш рекорд: ' + str(self.userrecord)))
                        return
                    else:
                        QMessageBox.warning(self, 'Ошибка', 'неверный пароль')

            else:
                break

    def instrumentsWiev(self, enable):
        if enable:
            self.instrumentShowel.show()
            self.instrumentFlag.show()
        else:
            self.instrumentFlag.hide()
            self.instrumentShowel.hide()

    def setinstrumentsPos(self):
        self.instrumentFlag.move(self.instrumentPos.x() + instrumentFlagOffset.x,
                                 self.instrumentPos.y() + instrumentFlagOffset.y)
        self.instrumentShowel.move(self.instrumentPos.x() + instrumentShowelOffset.x,
                                   self.instrumentPos.y() + instrumentShowelOffset.y)

    def generateMines(self):
        k = 0
        while k < self.minescount:
            x = randint(0, xsiz - 1)
            y = randint(0, ysiz - 1)
            if self.map[y][x].contains.typ == 'mine':
                continue
            self.map[y][x].setcontain(mine())
            # print(type(self.map[y][x]))
            if type(self.map[y][x]) is bigcell:
                # print('big')
                checked = set()
                for i in self.map[y][x].posits:
                    for j in circlevecs:
                        if not (0 <= i.x + j.x < xsiz and 0 <= i.y + j.y < ysiz):
                            # print('pos iggnor')
                            continue
                        if self.map[i.y + j.y][i.x + j.x].contains.typ == 'empty':
                            if id(self.map[i.y + j.y][i.x + j.x]) not in checked:
                                # print('scos', y + i.y + j.y, x + i.x + j.x)
                                self.map[i.y + j.y][i.x + j.x].contains.mines += 1
                                checked.add(id(self.map[i.y + j.y][i.x + j.x]))
            else:
                checked = set()
                for i in circlevecs:

                    if not (0 <= x + i.x < xsiz and 0 <= y + i.y < ysiz):
                        continue
                    if self.map[y + i.y][x + i.x].contains.typ == 'empty':
                        if id(self.map[y + i.y][x + i.x]) not in checked:
                            self.map[y + i.y][x + i.x].contains.mines += 1
                            checked.add(id(self.map[y + i.y][x + i.x]))

            k += 1

    def restartGame(self):
        self.resettimer.stop()
        print('reset')
        for i in self.map:
            for j in i:
                j.deleter()
        self.map = []
        self.createfield()
        self.initbttns()
        self.createbigcels()
        self.generateMines()
        self.firstStep = True
        self.ingame = True
        self.selectedcell = None
        self.timer.display(0)
        self.winbtn.hide()
        self.wintext.hide()
        self.hint.hide()
        self.flagsPlaced = 0
        self.flagstrueplaced = 0
        self.time = 0
        self.lastmovment = self.time
        self.loadliderboard()

    def timemather(self):
        self.time += 1
        self.timer.display(self.time)
        if abs(self.time - self.lastmovment > inactiontime):
            self.GameOver()

    def initUI(self):
        print('start init')
        self.setFixedSize(400, 260)
        self.map = []
        self.setWindowTitle('Сапёр')

        self.instrumentPos = QPoint(0, 0)  # инструменты
        self.instrumentShowel = QPushButton(self)
        self.instrumentShowel.resize(20, 20)
        self.instrumentShowel.setText(chr(25))
        self.instrumentShowel.clicked.connect(self.dig)
        self.instrumentFlag = QPushButton(self)
        self.instrumentFlag.resize(20, 20)
        self.instrumentFlag.setText(chr(16))
        self.instrumentFlag.clicked.connect(self.setFlag)
        self.instrumentsWiev(False)

        self.bigcells = 5
        self.minescount = 10
        self.resettimer = QTimer(self)
        self.resettimer.timeout.connect(self.restartGame)

        self.timer = QLCDNumber(self)
        self.timer.move(50, 1)

        self.mathtTimer = QTimer(self)
        self.mathtTimer.timeout.connect(self.timemather)

        self.winbtn = QPushButton(self)  # кнопка перезапуска
        self.winbtn.setText('сброс')
        self.winbtn.move(70, 230)
        self.winbtn.clicked.connect(self.restartGame)
        self.winbtn.setEnabled(False)
        self.winbtn.setEnabled(True)
        self.winbtn.hide()

        self.wintext = QLabel(self)
        self.wintext.setText('вы победили!')
        self.wintext.move(0, 230)
        self.wintext.hide()

        self.table = QTableWidget(self)  # создание таблицы
        self.table.move(220, 0)
        self.table.setColumnCount(2)
        self.table.setRowCount(5)
        self.table.resize(160, 200)
        self.table.setColumnWidth(1, 40)
        self.table.hide()

        self.hint = QLabel(self)
        self.hint.setText('для сохранения вам необходимо войти')
        self.hint.move(170, 230)
        self.hint.hide()

        self.loginbtn = QPushButton(self)  # связанное с кнопками управления уч. зап.
        self.loginbtn.setText('вход')
        self.loginbtn.move(220, 200)
        self.loginbtn.clicked.connect(self.login)

        self.regButton = QPushButton(self)
        self.regButton.move(300, 200)
        self.regButton.setText('регистрация')
        self.regButton.clicked.connect(self.regist)

        self.userLabel = QLabel(self)
        self.userLabel.hide()
        self.userLabel.move(150, 10)
        self.userrecordLabel = QLabel(self)
        self.userrecordLabel.move(220, 240)
        # self.userrecordLabel.setScaledContents(True)
        self.userrecordLabel.setText('                            ')
        # self.userrecordLabel.resize(100, 100) по другому не работает

        self.user = ''
        self.userPassword = ''
        self.userrecord = 0
        self.newUser = False
        # связанное с SQL
        self.con = sqlite3.connect("recods.sqlite")
        self.cur = self.con.cursor()
        self.restartGame()

        print('end init')

    def closeEvent(self, event):
        print('exit')
        self.con.close()

    def mousePressEvent(self, event):
        self.instrumentsWiev(False)


if __name__ == '__main__':
    app = QApplication(sys.argv)

    ex = Project()

    ex.show()

    sys.exit(app.exec())