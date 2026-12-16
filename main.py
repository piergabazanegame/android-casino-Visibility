import random
import sqlite3
from pathlib import Path
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.clock import Clock

Window.clearcolor = (.075,.045,.13,1)

class Casino(App):
    def build(self):
        self.title = 'Android Casino'
        self.db = sqlite3.connect(str(Path(self.user_data_dir)/'casino.db'))
        self.db.execute('CREATE TABLE IF NOT EXISTS players (nick TEXT PRIMARY KEY, balance INTEGER, wins INTEGER, losses INTEGER, draws INTEGER)')
        self.db.commit()
        self.rootbox = BoxLayout(orientation='vertical', padding=dp(18), spacing=dp(10))
        self.pending = False
        self.login_screen()
        return self.rootbox

    def label(self, text, size=20):
        w = Label(text=text, font_size=dp(size), color=(1,.83,.43,1), halign='center', valign='middle')
        w.bind(size=lambda obj, val: setattr(obj,'text_size',val))
        self.rootbox.add_widget(w)
        return w

    def button(self, text, action):
        w = Button(text=text, font_size=dp(18), size_hint_y=None, height=dp(48), background_normal='', background_color=(.29,.15,.46,1))
        w.bind(on_release=lambda *_: action())
        self.rootbox.add_widget(w)
        return w

    def field(self, hint, value=''):
        w = TextInput(hint_text=hint, text=value, multiline=False, size_hint_y=None, height=dp(48), font_size=dp(20))
        self.rootbox.add_widget(w)
        return w

    def login_screen(self):
        self.rootbox.clear_widgets()
        self.label('ANDROID CASINO',32)
        self.label('Virtual coins only')
        self.nickfield = self.field('Nickname')
        self.message = self.label('Choose your local profile',16)
        self.button('Enter',self.login)

    def login(self):
        nick = self.nickfield.text.strip()
        if not 1 <= len(nick) <= 24:
            self.message.text = 'Use 1–24 characters'; return
        self.nick = nick
        self.db.execute('INSERT OR IGNORE INTO players VALUES (?,1000,0,0,0)',(nick,))
        self.db.commit()
        self.menu()

    def stats(self):
        return self.db.execute('SELECT balance,wins,losses,draws FROM players WHERE nick=?',(self.nick,)).fetchone()

    def menu(self):
        self.pending = False
        self.rootbox.clear_widgets()
        balance,w,l,d = self.stats()
        self.label('ANDROID CASINO',30)
        self.label(f'{self.nick}\nBalance: {balance} coins',22)
        for name in ('Slots','Roulette','Dice','Blackjack'):
            self.button(name,lambda n=name:self.game(n))
        self.button('Statistics',self.statistics)
        if balance == 0: self.button('Reset virtual balance',self.reset)
        self.button('Switch profile',self.login_screen)

    def reset(self):
        self.db.execute('UPDATE players SET balance=1000 WHERE nick=? AND balance=0',(self.nick,)); self.db.commit(); self.menu()

    def statistics(self):
        self.rootbox.clear_widgets()
        b,w,l,d=self.stats()
        self.label('STATISTICS',30)
        self.label(f'Balance: {b}\nGames: {w+l+d}\nWins: {w}\nLosses: {l}\nDraws: {d}')
        self.button('Back',self.menu)

    def game(self,name):
        self.rootbox.clear_widgets(); self.pending=False; self.mode=name
        self.label(name.upper(),30)
        self.balance_label=self.label(f'Balance: {self.stats()[0]}')
        self.result=self.label('Place a virtual bet',22)
        self.betfield=self.field('Bet','10')
        self.controls=[]
        if name=='Roulette':
            for color in ('Red','Black','Green'):
                self.controls.append(self.button(color,lambda c=color:self.play(c)))
        else: self.controls.append(self.button('Play',self.play))
        self.back=self.button('Back',self.menu)

    def play(self,choice=None):
        if self.pending:return
        try: bet=int(self.betfield.text)
        except ValueError: self.result.text='Enter a whole number';return
        if not 0<bet<=self.stats()[0]:self.result.text='Invalid bet';return
        self.pending=True; self.bet=bet
        for w in self.controls+[self.back,self.betfield]:w.disabled=True
        if self.mode=='Blackjack':
            self.deck=list(range(1,14))*4;random.shuffle(self.deck)
            self.player=[self.deck.pop(),self.deck.pop()];self.dealer=[self.deck.pop(),self.deck.pop()]
            self.hitbutton=self.button('Hit',self.hit);self.standbutton=self.button('Stand',self.stand)
            self.show_cards()
            if self.score(self.player)==21 or self.score(self.dealer)==21:self.stand()
        else:
            self.result.text='Rolling...';Clock.schedule_once(lambda dt:self.resolve(choice),.55)

    def resolve(self,choice):
        b=self.bet
        if self.mode=='Slots':
            a=[random.choice(['7','BAR','STAR','GEM','BELL']) for _ in range(3)]
            reward=b*8 if len(set(a))==1 else b if len(set(a))==2 else 0
            msg=' | '.join(a)
        elif self.mode=='Dice':
            p=sum(random.randint(1,6) for _ in range(2));c=sum(random.randint(1,6) for _ in range(2))
            reward=b*2 if p>c else b if p==c else 0;msg=f'You: {p} | House: {c}'
        else:
            n=random.randint(0,36);red={1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36}
            color='Green' if n==0 else 'Red' if n in red else 'Black'
            reward=b*(36 if n==0 else 2) if choice==color else 0;msg=f'{n} — {color}'
        self.finish(reward,msg)

    @staticmethod
    def score(cards):
        total=sum(11 if c==1 else min(c,10) for c in cards)
        for _ in range(cards.count(1)):
            if total>21:total-=10
        return total

    @staticmethod
    def cards(cards):
        return ' '.join({1:'A',11:'J',12:'Q',13:'K'}.get(c,str(c)) for c in cards)

    def show_cards(self):
        self.result.text=f'You: {self.cards(self.player)} ({self.score(self.player)})\nDealer: {self.cards(self.dealer[:1])} ?'

    def hit(self):
        if not self.pending:return
        self.player.append(self.deck.pop());self.show_cards()
        if self.score(self.player)>=21:self.stand()

    def stand(self):
        if not self.pending:return
        p=self.score(self.player)
        while p<=21 and self.score(self.dealer)<17:self.dealer.append(self.deck.pop())
        d=self.score(self.dealer)
        reward=0 if p>21 else self.bet*2 if d>21 or p>d else self.bet if p==d else 0
        self.rootbox.remove_widget(self.hitbutton);self.rootbox.remove_widget(self.standbutton)
        self.finish(reward,f'You: {self.cards(self.player)} ({p})\nDealer: {self.cards(self.dealer)} ({d})')

    def finish(self,reward,msg):
        delta=reward-self.bet
        self.db.execute('UPDATE players SET balance=balance+?,wins=wins+?,losses=losses+?,draws=draws+? WHERE nick=?',(delta,int(delta>0),int(delta<0),int(delta==0),self.nick));self.db.commit()
        self.result.text=f'{msg}\nResult: {delta:+d} coins'
        self.balance_label.text=f'Balance: {self.stats()[0]}'
        self.pending=False
        for w in self.controls+[self.back,self.betfield]:w.disabled=False

    def on_stop(self):
        self.db.close()

if __name__=='__main__':Casino().run()
