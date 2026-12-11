from __future__ import annotations
import csv
import numpy as np
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QPen, QColor, QFont
from PySide6.QtWidgets import (QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,
 QPushButton,QTabWidget,QFrame,QMessageBox,QFileDialog,QComboBox,QDoubleSpinBox,QPlainTextEdit,QApplication)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from gui import runner
from gui.engine_view import EngineView

BLUE = "#1685B9"
GRAY = "#9AA9B8"

def style_axes(ax):
    for side in ("top","right"): ax.spines[side].set_visible(False)
    for side in ("left","bottom"): ax.spines[side].set_color("#C9D4DE")
    ax.tick_params(colors="#60778A",labelsize=9); ax.xaxis.label.set_color("#60778A"); ax.yaxis.label.set_color("#60778A")

class Metric(QFrame):
    def __init__(self, title, unit):
        super().__init__()
        self.setObjectName("metric")
        l=QVBoxLayout(self); l.setContentsMargins(12,9,12,9); l.setSpacing(3)
        cap=QLabel(title.upper()); cap.setObjectName("cap")
        self.val=QLabel("—"); self.val.setObjectName("val")
        u=QLabel(unit); u.setObjectName("unit")
        l.addWidget(cap); l.addWidget(self.val); l.addWidget(u)
    def set_value(self, value): self.val.setText(str(value))

class Trajectory(QWidget):
    """Perfil esquemático da subida. Os pontos vêm normalizados a [0, 1] (x e y normalizados em separado)."""
    def __init__(self):
        super().__init__(); self.setMinimumHeight(200); self.points=[]; self.markers=[]
    def set_points(self, points, markers=None): self.points=points; self.markers=markers or []; self.update()
    def paintEvent(self, e):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor("#F4F8FC"))
        w,h=self.width(),self.height(); base=h-30
        p.setPen(QPen(QColor("#E0E8F0"),1))
        for x in range(24,w,42): p.drawLine(x,12,x,base)
        for y in range(20,base,35): p.drawLine(12,y,w-12,y)
        p.fillRect(0,base,w,30,QColor("#E5EEE4")); p.setPen(QColor("#8197A9")); p.drawLine(0,base,w,base)
        p.setFont(QFont("Segoe UI",9)); p.setPen(QColor("#60778A")); p.drawText(14,18,"ASCENT PROFILE · 2D")
        if self.points:
            coords=[(24+x*(w-48),base-y*(h-58)) for x,y in self.points]
            p.setPen(QPen(QColor("#1886C1"),2))
            for a,b in zip(coords,coords[1:]): p.drawLine(int(a[0]),int(a[1]),int(b[0]),int(b[1]))
            for x,y,label in self.markers:
                cx,cy=24+x*(w-48),base-y*(h-58)
                p.setPen(QPen(QColor("#FFFFFF"),2)); p.setBrush(QColor("#E88C3C")); p.drawEllipse(int(cx)-5,int(cy)-5,10,10)
                p.setPen(QColor("#43596B")); tw=p.fontMetrics().horizontalAdvance(label)
                p.drawText(int(cx)-9-tw if cx+9+tw>w-8 else int(cx)+9,int(cy)+4,label)   # à esquerda se faltar espaço à direita
            hx,hy=coords[-1]                     # posição atual do veículo
            p.setPen(QPen(QColor("#FFFFFF"),2)); p.setBrush(QColor("#1886C1")); p.drawEllipse(int(hx)-6,int(hy)-6,12,12)
        else:
            p.setPen(QColor("#71869A")); p.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,"Press “Run simulation” to display the ascent trajectory")
        # schematic rocket icon
        p.setPen(QPen(QColor("#43596B"),1)); p.setBrush(QColor("#FAFCFE"))
        p.drawRoundedRect(int(w*.18)-5,base-40,10,30,3,3)
        p.setBrush(QColor("#D1DCE7")); p.drawLine(int(w*.18)-5,base-10,int(w*.18)-11,base+1); p.drawLine(int(w*.18)+5,base-10,int(w*.18)+11,base+1)
        p.setBrush(QColor("#E88C3C")); p.drawLine(int(w*.18),base-10,int(w*.18),base+6)

class Plot(QWidget):
    def __init__(self):
        super().__init__(); lay=QVBoxLayout(self)
        self.fig=Figure(figsize=(7,4),layout="constrained"); self.canvas=FigureCanvas(self.fig); lay.addWidget(self.canvas)
        self.empty()
    def empty(self):
        self.fig.clear(); ax=self.fig.add_subplot(111); ax.set_title("Waiting for simulation data")
        ax.set_xlabel("Time (s)"); ax.grid(alpha=.25)
        ax.text(.5,.5,"Run simulation to populate this plot",ha="center",va="center",transform=ax.transAxes,color="#7A8EA1")
        self.canvas.draw_idle()
    def draw_panels(self,t,panels,events):
        """Um subgráfico por grandeza (cada uma com o seu eixo, nunca dois eixos y no mesmo gráfico)."""
        self.fig.clear(); axes=self.fig.subplots(len(panels),1,sharex=True,squeeze=False)[:,0]
        for ax,(title,ylabel,y) in zip(axes,panels):
            ax.plot(t,y,color=BLUE,lw=2); ax.set_title(title,loc="left",fontsize=10); ax.set_ylabel(ylabel,fontsize=9); ax.grid(alpha=.25); style_axes(ax)
            for name,time in events.items():
                if name!="Liftoff": ax.axvline(time,color=GRAY,ls="--",lw=1)
        axes[0].annotate("  ".join(f"{n} {tm:.0f} s" for n,tm in events.items() if n!="Liftoff"),(1,1.02),xycoords="axes fraction",ha="right",fontsize=8,color="#60778A")
        axes[-1].set_xlabel("Time (s)",fontsize=9); self.canvas.draw_idle()
    def draw_budget(self,b):
        """Cascata do Δv: ideal no vácuo -> perdas -> velocidade no MECO."""
        self.fig.clear(); ax=self.fig.add_subplot(111)
        losses=[("Ambient\npressure",b.back_pressure_loss),("Gravity",b.gravity_loss),("Drag",b.drag_loss),("Steering",b.steering_loss)]
        level=b.ideal_vacuum; ax.bar(0,level,color=BLUE,width=.7); ax.annotate(f"{level:,.0f}",(0,level),xytext=(0,3),textcoords="offset points",ha="center",fontsize=9)
        for i,(name,loss) in enumerate(losses,start=1):
            ax.bar(i,loss,bottom=level-loss,color=GRAY,width=.7)
            ax.annotate(f"−{loss:,.0f}" if loss>=.5 else "≈ 0",(i,level),xytext=(0,3),textcoords="offset points",ha="center",fontsize=9); level-=loss
        last=len(losses)+1; ax.bar(last,b.final_speed,color=BLUE,width=.7)
        ax.annotate(f"{b.final_speed:,.0f}",(last,b.final_speed),xytext=(0,3),textcoords="offset points",ha="center",fontsize=9)
        ax.set_xticks(range(last+1)); ax.set_xticklabels(["Ideal Δv\n(vacuum)"]+[n for n,_ in losses]+["Speed at\nMECO"])
        ax.set_ylabel("Δv (m/s)",fontsize=9); ax.set_title("Δv budget up to MECO",loc="left",fontsize=10); ax.grid(axis="y",alpha=.25); style_axes(ax); ax.set_ylim(0,b.ideal_vacuum*1.12); self.canvas.draw_idle()

class MainWindow(QMainWindow):
    SPEEDS=[1,2,5,10]
    def __init__(self):
        super().__init__(); self.setWindowTitle("Falcon 9 | Flight Simulator"); self.resize(1200,860); self.results=None
        self._t=None; self.play_time=0.0
        self.timer=QTimer(self); self.timer.setInterval(33); self.timer.timeout.connect(self._tick)
        self.setStyleSheet("""
        QMainWindow,QWidget{background:#F4F7FA;color:#24394D;font-family:'Segoe UI';font-size:10pt}
        QLabel{background:transparent}
        QLabel#title{font-size:25pt;font-weight:700;color:#1D344A}
        QLabel#sub{color:#71859A;font-size:9pt;letter-spacing:1px}
        QLabel#status{color:#248454;background:#E5F4EB;padding:8px 12px;border-radius:8px;font-weight:600}
        QFrame#panel,QFrame#metric{background:white;border:1px solid #DCE5ED;border-radius:9px}
        QLabel#cap{color:#6D8296;font-size:8pt;font-weight:600}
        QLabel#val{color:#1C344A;font-size:20pt;font-weight:650}
        QLabel#unit{color:#7A8EA1;font-size:8pt}
        QLabel#field{color:#6D8296;font-size:8pt;font-weight:600}
        QTabWidget::pane{border:1px solid #DCE5ED;background:white;border-radius:8px}
        QTabBar::tab{background:#E9EFF5;color:#61778B;padding:10px 18px;margin-right:3px;border-top-left-radius:5px;border-top-right-radius:5px}
        QTabBar::tab:selected{background:white;color:#167CB3;font-weight:650;border-bottom:2px solid #1685C5}
        QPushButton,QComboBox,QDoubleSpinBox{background:white;border:1px solid #D1DDE8;color:#344C62;padding:6px 10px;border-radius:7px}
        QPushButton#primary{background:#167DB5;color:white;border:0;font-weight:600;padding:8px 16px}
        QPlainTextEdit{background:white;border:0;font-family:Consolas,'Courier New',monospace;font-size:10pt}
        """)
        central=QWidget(); root=QVBoxLayout(central); root.setContentsMargins(20,18,20,16); root.setSpacing(12)
        head=QHBoxLayout(); brand=QVBoxLayout(); t=QLabel("FALCON 9"); t.setObjectName("title")
        sub=QLabel("BLOCK 5  /  STARLINK MISSION  /  FIRST STAGE"); sub.setObjectName("sub")
        brand.addWidget(t); brand.addWidget(sub); head.addLayout(brand); head.addStretch()
        self.status=QLabel("●  READY"); self.status.setObjectName("status"); head.addWidget(self.status); root.addLayout(head)
        tabs=QTabWidget(); root.addWidget(tabs,1)
        mission=QWidget(); analysis=QWidget(); self.engine_view=EngineView(runner.default_nozzle())
        tabs.addTab(mission,"  Mission Control  "); tabs.addTab(analysis,"  Flight Analysis  "); tabs.addTab(self.engine_view,"  Engine  ")
        ml=QVBoxLayout(mission); ml.setContentsMargins(12,12,12,12); ml.setSpacing(11)
        config=QFrame(); config.setObjectName("panel"); cl=QHBoxLayout(config); cl.setContentsMargins(12,8,12,8)
        for label in ["VEHICLE  Falcon 9 Block 5","STAGE  First stage","ENGINES  9 × Merlin 1D","TARGET  MECO"]:
            cl.addWidget(QLabel(label)); cl.addSpacing(15)
        cl.addStretch(); ml.addWidget(config)
        # ---- Inputs da simulação (a massa é INPUT) ----
        inputs=QFrame(); inputs.setObjectName("panel"); il=QHBoxLayout(inputs); il.setContentsMargins(12,8,12,8); il.setSpacing(14)
        d=runner.default_inputs(); self.fields={}
        specs=[("initial_mass","LIFTOFF MASS",(100000,700000,1000,0,d.initial_mass," kg")),
               ("propellant_burned","PROPELLANT BURNED",(50000,400000,1000,0,d.propellant_burned," kg")),
               ("kick_angle_deg","PITCH KICK",(0,5,.05,2,d.kick_angle_deg," °")),
               ("vertical_time","VERTICAL RISE",(0,30,1,0,d.vertical_time," s")),
               ("g_limit","G LIMIT",(0,8,.1,1,d.g_limit," g")),
               ("cd_factor","Cd FACTOR",(.2,2,.05,2,d.cd_factor," ×"))]
        for key,label,(lo,hi,step,dec,val,suf) in specs:
            box=QVBoxLayout(); box.setSpacing(2); cap=QLabel(label); cap.setObjectName("field")
            s=QDoubleSpinBox(); s.setRange(lo,hi); s.setSingleStep(step); s.setDecimals(dec); s.setValue(val); s.setSuffix(suf); s.setKeyboardTracking(False)
            if key=="g_limit": s.setSpecialValueText("off")
            box.addWidget(cap); box.addWidget(s); il.addLayout(box); self.fields[key]=s
        il.addStretch(); ml.addWidget(inputs)
        scenePanel=QFrame(); scenePanel.setObjectName("panel"); sl=QVBoxLayout(scenePanel); sl.setContentsMargins(12,8,12,8)
        sl.addWidget(QLabel("FLIGHT VISUALIZATION")); self.scene=Trajectory(); sl.addWidget(self.scene); ml.addWidget(scenePanel,2)
        ml.addWidget(QLabel("LIVE TELEMETRY")); grid=QGridLayout(); grid.setSpacing(9)
        self.metrics={}
        specs=[("Altitude","km"),("Velocity","m/s"),("Mach","—"),("Acceleration","m/s² (proper)"),("Vehicle mass","kg"),("Thrust","kN"),("Dynamic pressure","kPa"),("Mission time","s")]
        for i,(name,unit) in enumerate(specs):
            card=Metric(name,unit); grid.addWidget(card,i//4,i%4); self.metrics[name]=card
        ml.addLayout(grid)
        ctl=QHBoxLayout(); run=QPushButton("Run simulation"); run.setObjectName("primary"); run.clicked.connect(self.run_simulation)
        skip=QPushButton("Skip to end"); skip.clicked.connect(self.skip_to_end)
        reset=QPushButton("Reset"); reset.clicked.connect(self.reset); ctl.addWidget(run); ctl.addWidget(skip); ctl.addWidget(reset)
        self.speed=QComboBox(); self.speed.addItems([f"Playback speed · {s}×" for s in self.SPEEDS]); self.speed.setCurrentIndex(2); ctl.addWidget(self.speed); ctl.addStretch()
        self.events_label=QLabel(); self.events_label.setTextFormat(Qt.TextFormat.RichText); ctl.addWidget(self.events_label); ml.addLayout(ctl)
        al=QVBoxLayout(analysis); al.setContentsMargins(12,12,12,12)
        top=QHBoxLayout(); top.addWidget(QLabel("FLIGHT ANALYSIS")); top.addStretch()
        self.export=QPushButton("Export CSV"); self.export.clicked.connect(self.export_csv); self.export.setEnabled(False); top.addWidget(self.export); al.addLayout(top)
        plots=QTabWidget(); self.plotpanels={}
        for tab in ["Altitude","Velocity","Mach","Mass & Thrust","Aerodynamics","Loads & Throttle","Δv Budget"]:
            pane=Plot(); self.plotpanels[tab]=pane; plots.addTab(pane,tab.replace("&","&&"))
        self.summary=QPlainTextEdit(); self.summary.setReadOnly(True); self.summary.setPlainText("Run the simulation to see the summary."); plots.addTab(self.summary,"Summary")
        al.addWidget(plots,1)
        al.addWidget(QLabel("Plots display numerical output from the simulation; no sample values are fabricated."))
        root.addWidget(QLabel("Orbital Mechanics Project · Flight dynamics simulation")); self.setCentralWidget(central)
        self.update_events(None)

    # ---------- estado visual ----------
    def set_status(self,text,error=False):
        self.status.setText(text)
        self.status.setStyleSheet("color:#B23A3A;background:#F8E3E3;padding:8px 12px;border-radius:8px;font-weight:600" if error else "")
    def current_inputs(self):
        return runner.SimulationInputs(**{k:s.value() for k,s in self.fields.items()})
    def set_inputs(self,i):
        for k,s in self.fields.items(): s.setValue(getattr(i,k))
    def speed_factor(self): return self.SPEEDS[self.speed.currentIndex()]

    # ---------- simulação ----------
    def run_simulation(self):
        self.stop_playback()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            data=runner.to_gui_data(runner.run_simulation(self.current_inputs()))
        except (ValueError,RuntimeError) as exc:
            QApplication.restoreOverrideCursor(); self.set_status("●  ERROR",error=True)
            QMessageBox.warning(self,"Simulation failed",str(exc)); return
        QApplication.restoreOverrideCursor()
        self.load_results(data)
        if data["stop_reason"]!="meco":
            self.set_status("●  STOPPED BEFORE MECO",error=True)
            QMessageBox.warning(self,"Simulation stopped early",f"The simulation ended with reason “{data['stop_reason']}” before reaching MECO. Check thrust-to-weight and the inputs.")
        self.start_playback()
    def load_results(self,data):
        """Integration interface: 'data' vem de gui.runner.to_gui_data (listas de resultados reais do solver)."""
        self.results=data; t=data["time_s"]; self._t=np.asarray(t); ev=data["events"]
        alt=[v/1000 for v in data["altitude_m"]]
        panels={"Altitude":[("Altitude vs Time","Altitude (km)",alt)],
                "Velocity":[("Velocity vs Time","Velocity (m/s)",data["velocity_m_s"])],
                "Mach":[("Mach vs Time","Mach",data["mach"])],
                "Mass & Thrust":[("Vehicle mass","Mass (kg)",data["mass_kg"]),("Thrust","Thrust (kN)",[v/1000 for v in data["thrust_N"]])],
                "Aerodynamics":[("Dynamic pressure","q (kPa)",[v/1000 for v in data["dynamic_pressure_Pa"]]),("Drag force","Drag (kN)",[v/1000 for v in data["drag_N"]])],
                "Loads & Throttle":[("Load factor","Load (g)",data["g_load"]),("Throttle","Throttle (%)",[v*100 for v in data["throttle"]])]}
        for tab,p in panels.items(): self.plotpanels[tab].draw_panels(t,p,ev)
        self.plotpanels["Δv Budget"].draw_budget(data["delta_v"])
        self.summary.setPlainText(data["summary_text"])
        self.export.setEnabled(True); self.play_time=0.0; self.show_frame(0)
        self.set_status("●  FLIGHT DATA LOADED")
    def show_frame(self,i):
        """Mostra o instante i: telemetria, trajetória até aqui e eventos já ocorridos."""
        d=self.results; i=max(0,min(i,len(self._t)-1))
        vals={"Altitude":f'{d["altitude_m"][i]/1000:.2f}',"Velocity":f'{d["velocity_m_s"][i]:.1f}',
              "Mach":f'{d["mach"][i]:.2f}',"Acceleration":f'{d["acceleration_m_s2"][i]:.2f}',
              "Vehicle mass":f'{d["mass_kg"][i]:.0f}',"Thrust":f'{d["thrust_N"][i]/1000:.1f}',
              "Dynamic pressure":f'{d["dynamic_pressure_Pa"][i]/1000:.2f}',"Mission time":f'{self._t[i]:.1f}'}
        for k,v in vals.items(): self.metrics[k].set_value(v)
        markers=[(*xy,name) for name,xy in d["event_points"].items() if self._t[i]>=d["events"][name]]
        self.scene.set_points(d["trajectory_xy"][:i+1],markers); self.update_events(self._t[i])
        self.engine_view.update_frame(d["throttle"][i],d["ambient_pressure_Pa"][i],self._t[i],d["altitude_m"][i])
    def update_events(self,now):
        names=self.results["events"] if self.results else {"Liftoff":None,"Max Q":None,"MECO":None}; parts=[]
        for name,tm in names.items():
            done=now is not None and tm is not None and now>=tm
            parts.append(f'<span style="color:{"#248454" if done else "#8A9BAC"};font-weight:{700 if done else 400}">{name}</span>'+(f' <span style="color:#8A9BAC">{tm:.0f} s</span>' if done and tm else ""))
        self.events_label.setText("MISSION EVENTS &nbsp; "+" &nbsp;·&nbsp; ".join(parts))

    # ---------- reprodução ----------
    def start_playback(self):
        if self.results is None: return
        self.play_time=0.0; self.timer.start(); self.set_status("●  RUNNING")
    def stop_playback(self): self.timer.stop()
    def _tick(self):
        self.play_time+=self.timer.interval()/1000*self.speed_factor(); end=float(self._t[-1]); finished=self.play_time>=end
        self.show_frame(int(np.searchsorted(self._t,min(self.play_time,end))))
        if finished: self.finish_playback()
    def finish_playback(self):
        self.stop_playback(); self.show_frame(len(self._t)-1)
        self.set_status("●  MECO REACHED" if self.results["stop_reason"]=="meco" else "●  STOPPED BEFORE MECO",error=self.results["stop_reason"]!="meco")
    def skip_to_end(self):
        if self.results is not None: self.finish_playback()
    def reset(self):
        self.stop_playback(); self.results=None; self._t=None; self.scene.set_points([])
        for m in self.metrics.values(): m.set_value("—")
        for p in self.plotpanels.values(): p.empty()
        self.summary.setPlainText("Run the simulation to see the summary.")
        self.set_inputs(runner.default_inputs()); self.update_events(None); self.engine_view.set_idle(); self.set_status("●  READY"); self.export.setEnabled(False)
    def export_csv(self):
        if not self.results:return
        file,_=QFileDialog.getSaveFileName(self,"Export flight data","falcon9_results.csv","CSV (*.csv)")
        if not file:return
        n=len(self.results["time_s"])
        cols={k:v for k,v in self.results.items() if isinstance(v,list) and k!="trajectory_xy" and len(v)==n}
        with open(file,"w",newline="",encoding="utf-8") as f:
            writer=csv.writer(f); writer.writerow(cols.keys()); writer.writerows(zip(*cols.values()))
        QMessageBox.information(self,"Export complete",f"Saved to:\n{file}")

def main():
    app=QApplication([]); app.setStyle("Fusion"); win=MainWindow(); win.show(); app.exec()
if __name__=="__main__": main()
