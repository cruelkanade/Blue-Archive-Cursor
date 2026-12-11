"""Lightweight rounded Tk widgets. No browser engine or extra dependencies."""
import math
import tkinter as tk
import tkinter.font as tkfont

BG='#ffffff'; SIDE='#f7f7f8'; PAPER='#ffffff'; INK='#202123'; MUTED='#6b6b70'
LINE='#e5e5e7'; HOVER='#f0f0f1'; SELECT='#e9e9eb'; ACCENT='#202123'; ACCENT_ACTIVE='#444447'
FONT=('Noto Sans CJK SC',-14); SMALL=('Noto Sans CJK SC',-12); HEAD=('Noto Sans CJK SC',-15,'bold')
TITLE=('Noto Sans CJK SC',-19,'bold')

def rounded(c,x1,y1,x2,y2,r,fill,outline='',width=1,**kwargs):
    r=min(r,(x2-x1)/2,(y2-y1)/2)
    # Sample actual quarter circles; Tk's spline polygons otherwise produce
    # visibly bevelled corners on small controls.
    points=[]
    for cx,cy,start in ((x2-r,y1+r,-90),(x2-r,y2-r,0),(x1+r,y2-r,90),(x1+r,y1+r,180)):
        for step in range(13):
            theta=math.radians(start+90*step/12)
            points.extend((cx+r*math.cos(theta),cy+r*math.sin(theta)))
    return c.create_polygon(points,fill=fill,outline=outline,width=width,**kwargs)

def icon(c,name,x,y,color=INK):
    # Compact outline icons matching the monochrome control palette.
    def line(*p):c.create_line(*[v+(x if i%2==0 else y) for i,v in enumerate(p)],fill=color,width=1.5,capstyle='round',joinstyle='round')
    if name=='chevron':line(-3,-2,0,1.5,3,-2)
    elif name=='right':line(-2,-4,2,0,-2,4)
    elif name=='more':
        for dx in (-5,0,5):c.create_oval(x+dx-1.1,y-1.1,x+dx+1.1,y+1.1,fill=color,outline='')
    elif name=='plus':line(-6,0,6,0);line(0,-6,0,6)
    elif name=='check':line(-5,0,-1,4,6,-4)
    elif name=='refresh':
        c.create_arc(x-6,y-6,x+6,y+6,start=40,extent=290,style='arc',outline=color,width=1.5);line(6,-6,6,-1,1,-1)
    elif name=='browser':
        c.create_oval(x-6.5,y-6.5,x+6.5,y+6.5,outline=color,width=1.5);c.create_oval(x-3,y-6.5,x+3,y+6.5,outline=color,width=1.2);line(-6,0,6,0)
    elif name=='terminal':
        c.create_rectangle(x-7,y-5.5,x+7,y+5.5,outline=color,width=1.3);line(-4,-2,-1,0,-4,2);line(1,3,4,3)
    elif name=='save':
        line(-6,-6,3,-6,6,-3,6,6,-6,6,-6,-6);line(-3,-6,-3,-1,3,-1,3,-6);line(-3,6,-3,2,3,2,3,6)
    elif name=='trash':line(-7,-4,7,-4);line(-4,-4,-3,6,3,6,4,-4);line(-2,-6,2,-6);line(-1,-1,-1,3);line(1,-1,1,3)
    elif name=='reset':
        c.create_arc(x-6,y-6,x+6,y+6,start=130,extent=290,style='arc',outline=color,width=1.5);line(-6,-6,-6,-1,-1,-1)
    elif name=='layers':line(-7,-2,0,-6,7,-2,0,2,-7,-2);line(-7,1,0,5,7,1)
    elif name=='info':
        c.create_oval(x-6.5,y-6.5,x+6.5,y+6.5,outline=color,width=1.4);line(0,0,0,4);c.create_oval(x-.8,y-3.5,x+.8,y-1.9,fill=color,outline='')

class Pill(tk.Canvas):
    """One focusable rounded control, with optional textvariable and chevron."""
    def __init__(self,parent,text='',command=None,variable=None,width=120,height=36,bg=BG,kind='ghost',glyph=None,arrow=False,font=FONT):
        super().__init__(parent,width=width,height=height,bg=bg,highlightthickness=0,bd=0,takefocus=1,cursor='hand2')
        self.text=text;self.variable=variable;self.command=command;self.kind=kind;self.glyph=glyph;self.arrow=arrow;self.font=font;self.hover=False;self.focused=False;self.opened=False
        self.trace=variable.trace_add('write',lambda *_:self.draw()) if variable else None
        self.bind('<Configure>',lambda e:self.draw());self.bind('<Enter>',lambda e:self.state(True));self.bind('<Leave>',lambda e:self.state(False))
        self.bind('<FocusIn>',lambda e:self.focus_state(True));self.bind('<FocusOut>',lambda e:self.focus_state(False))
        self.bind('<Button-1>',lambda e:self.invoke());self.bind('<Return>',lambda e:self.invoke());self.bind('<space>',lambda e:self.invoke())
        self.bind('<Destroy>',self.cleanup,add='+');self.draw()
    def cleanup(self,event):
        if event.widget==self and self.variable is not None and self.trace:
            try:self.variable.trace_remove('write',self.trace)
            except tk.TclError:pass
            self.trace=None
    def state(self,value):self.hover=value;self.draw()
    def focus_state(self,value):self.focused=value;self.draw()
    def invoke(self):
        self.focus_set()
        if self.command:self.command()
        return 'break'
    def draw(self):
        if not self.winfo_exists():return
        self.delete('all');w=self.winfo_width();h=self.winfo_height()
        if w<2:w=int(self.cget('width'))
        if h<2:h=int(self.cget('height'))
        primary=self.kind=='primary'; active=self.hover or self.opened
        fill=(ACCENT_ACTIVE if active else ACCENT) if primary else (HOVER if active else self.cget('bg'))
        border='#a1a1aa' if self.focused else (LINE if self.kind=='outline' else '')
        rounded(self,1,1,w-1,h-1,min(17 if primary else 10,h/2),fill,border)
        fg=PAPER if primary else INK
        t=str(self.variable.get() if self.variable else self.text)
        if not t and self.glyph:icon(self,self.glyph,w/2,h/2,fg);return
        left=12+(20 if self.glyph else 0);right=23 if self.arrow else 12
        f=tkfont.Font(root=self,font=self.font);available=max(10,w-left-right)
        if f.measure(t)>available:
            while t and f.measure(t+'…')>available:t=t[:-1]
            t+='…'
        if self.glyph:icon(self,self.glyph,15,h/2,fg)
        if self.arrow:icon(self,'chevron',w-14,h/2,MUTED)
        self.create_text(left if self.arrow or self.glyph else w/2,h/2,text=t,fill=fg,font=self.font,anchor='w' if self.arrow or self.glyph else 'center')

class Popup:
    """Custom dropdown, local grab, Escape/outside dismissal and keyboard navigation.

    Entries are (label, callback, icon, checked); None inserts a separator.
    Long lists scroll; callbacks run only after the popup has been destroyed.
    """
    def __init__(self,root,anchor,entries,width=254,align='left',heading=None,on_close=None):
        self.root=root;self.anchor=anchor;self.entries=list(entries);self.on_close=on_close;self.closed=False;self.hot=-1;self.rows=[];self.width=width
        self.win=tk.Toplevel(root);self.win.withdraw();self.win.overrideredirect(True);self.win.transient(root);self.win.configure(bg=PAPER)
        self.canvas=tk.Canvas(self.win,bg=PAPER,bd=0,highlightthickness=0,takefocus=1);self.canvas.pack(fill='both',expand=True)
        y=8;self.heading=heading
        if heading:y+=29
        for i,entry in enumerate(self.entries):
            h=10 if entry is None else 36;self.rows.append((i,y,y+h));y+=h
        self.total=y+8;screenh=root.winfo_screenheight();self.height=min(self.total,440,max(160,screenh-30));self.canvas.configure(width=width,height=self.height,scrollregion=(0,0,width,self.total))
        self.draw();root.update_idletasks();ax=anchor.winfo_rootx();ay=anchor.winfo_rooty();aw=anchor.winfo_width();ah=anchor.winfo_height();sw=root.winfo_screenwidth()
        x=ax if align=='left' else ax+aw-width;x=max(6,min(x,sw-width-6));below=ay+ah+5;y=below if below+self.height<=screenh-5 else max(5,ay-self.height-5)
        self.win.geometry(f'{width}x{self.height}+{x}+{y}');self.win.deiconify();self.win.lift();self.win.update_idletasks();self.win.grab_set();self.canvas.focus_force()
        anchor.opened=True;anchor.draw()
        self.canvas.bind('<Motion>',self.motion);self.canvas.bind('<Leave>',lambda e:self.select(-1));self.win.bind('<ButtonPress-1>',self.press)
        self.win.bind('<Escape>',lambda e:self.close());self.win.bind('<Up>',lambda e:self.step(-1));self.win.bind('<Down>',lambda e:self.step(1));self.win.bind('<Return>',lambda e:self.activate(self.hot));self.win.bind('<space>',lambda e:self.activate(self.hot));self.win.bind('<Tab>',lambda e:self.step(-1 if e.state&1 else 1));self.win.bind('<ISO_Left_Tab>',lambda e:self.step(-1))
        self.win.bind('<Button-4>',lambda e:self.scroll(-1));self.win.bind('<Button-5>',lambda e:self.scroll(1));self.win.bind('<MouseWheel>',lambda e:self.scroll(-1 if e.delta>0 else 1));self.win.bind('<FocusOut>',self.focus_out)
        self.win.bind('<Destroy>',self.destroyed,add='+')
    def draw(self):
        c=self.canvas;c.delete('all');w=self.width
        rounded(c,0.5,.5,w-.5,self.total-.5,12,PAPER,LINE)
        if self.heading:c.create_text(15,21,text=self.heading,font=SMALL,fill=MUTED,anchor='w')
        for i,top,bot in self.rows:
            entry=self.entries[i]
            if entry is None:c.create_line(12,(top+bot)/2,w-12,(top+bot)/2,fill=LINE);continue
            label,_,glyph,checked=entry;mid=(top+bot)/2
            if i==self.hot:rounded(c,5,top+1,w-5,bot-1,8,HOVER)
            if glyph:icon(c,glyph,22,mid)
            tx=39 if glyph else 15;f=tkfont.Font(root=self.root,font=FONT);label=str(label);avail=w-tx-28
            if f.measure(label)>avail:
                while label and f.measure(label+'…')>avail:label=label[:-1]
                label+='…'
            c.create_text(tx,mid,text=label,font=FONT,fill=INK,anchor='w')
            if checked:icon(c,'check',w-20,mid)
    def focus_out(self,event):
        self.win.after_idle(self.check_focus)
    def check_focus(self):
        if self.closed:return
        try:f=self.win.focus_get()
        except tk.TclError:return
        if f is None or f.winfo_toplevel()!=self.win:self.close(restore=False)
    def destroyed(self,event):
        if event.widget==self.win and not self.closed:self.close(restore=False,destroy=False)
    def select(self,i):
        if i!=self.hot:self.hot=i;self.draw()
    def index(self,y):
        y=self.canvas.canvasy(y)
        return next((i for i,t,b in self.rows if t<=y<b and self.entries[i] is not None),-1)
    def motion(self,event):self.select(self.index(event.y))
    def press(self,event):
        x=event.x_root-self.win.winfo_rootx();y=event.y_root-self.win.winfo_rooty()
        if not (0<=x<self.width and 0<=y<self.height):self.close();return 'break'
        return self.activate(self.index(y))
    def step(self,delta):
        ids=[i for i,x in enumerate(self.entries) if x is not None]
        if not ids:return 'break'
        pos=ids.index(self.hot)+delta if self.hot in ids else (0 if delta>0 else -1);i=ids[pos%len(ids)];self.select(i)
        _,top,bot=self.rows[i];offset=self.canvas.canvasy(0)
        if top<offset:self.canvas.yview_moveto(top/self.total)
        elif bot>offset+self.height:self.canvas.yview_moveto((bot-self.height)/self.total)
        return 'break'
    def scroll(self,direction):
        if self.total>self.height:self.canvas.yview_scroll(direction*3,'units');self.select(-1)
        return 'break'
    def activate(self,i):
        if 0<=i<len(self.entries) and self.entries[i] is not None:
            callback=self.entries[i][1];self.close();callback()
        return 'break'
    def close(self,restore=True,destroy=True):
        if self.closed:return 'break'
        self.closed=True
        try:
            if self.win.grab_current()==self.win:self.win.grab_release()
        except tk.TclError:pass
        if destroy:
            try:self.win.destroy()
            except tk.TclError:pass
        try:
            if self.anchor.winfo_exists():
                self.anchor.opened=False;self.anchor.draw()
                if restore:self.anchor.focus_set()
        except tk.TclError:pass
        if self.on_close:self.on_close()
        return 'break'
