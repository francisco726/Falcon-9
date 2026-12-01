from __future__ import annotations
import csv
from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPen, QColor, QFont
from PySide6.QtWidgets import (QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,
 QPushButton,QTabWidget,QFrame,QMessageBox,QFileDialog,QComboBox)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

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
    def __init__(self):
        super().__init__(); self.setMinimumHeight(265); self.points=[]
    def set_points(self, points): self.points=points; self.update()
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
        else:
            p.setPen(QColor("#71869A")); p.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,"Simulation trajectory will be displayed here")
        # schematic rocket icon
        p.setPen(QPen(QColor("#43596B"),1)); p.setBrush(QColor("#FAFCFE"))
        p.drawRoundedRect(int(w*.18)-5,base-40,10,30,3,3)
        p.setBrush(QColor("#D1DCE7")); p.drawLine(int(w*.18)-5,base-10,int(w*.18)-11,base+1); p.drawLine(int(w*.18)+5,base-10,int(w*.18)+11,base+1)
        p.setBrush(QColor("#E88C3C")); p.drawLine(int(w*.18),base-10,int(w*.18),base+6)

class Plot(QWidget):
    def __init__(self):
        super().__init__(); lay=QVBoxLayout(self)
        self.fig=Figure(figsize=(7,4),tight_layout=True); self.canvas=FigureCanvas(self.fig); lay.addWidget(self.canvas)
        self.ax=self.fig.add_subplot(111); self.empty()
    def empty(self):
        self.ax.clear(); self.ax.set_title("Waiting for simulation data")
        self.ax.set_xlabel("Time (s)"); self.ax.grid(alpha=.25)
        self.ax.text(.5,.5,"Run simulation to populate this plot",ha="center",va="center",transform=self.ax.transAxes,color="#7A8EA1")
        self.canvas.draw_idle()
    def draw_data(self,t,y,title,ylabel):
        self.ax.clear(); self.ax.plot(t,y,color="#1685B9",lw=2); self.ax.set_title(title)
        self.ax.set_xlabel("Time (s)"); self.ax.set_ylabel(ylabel); self.ax.grid(alpha=.25); self.fig.tight_layout(); self.canvas.draw_idle()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("Falcon 9 | Flight Simulator"); self.resize(1200,800); self.results=None
        self.setStyleSheet("""
        QMainWindow,QWidget{background:#F4F7FA;color:#24394D;font-family:'Segoe UI';font-size:10pt}
        QLabel#title{font-size:25pt;font-weight:700;color:#1D344A}
        QLabel#sub{color:#71859A;font-size:9pt;letter-spacing:1px}
        QLabel#status{color:#248454;background:#E5F4EB;padding:8px 12px;border-radius:8px;font-weight:600}
        QFrame#panel,QFrame#metric{background:white;border:1px solid #DCE5ED;border-radius:9px}
        QLabel#cap{color:#6D8296;font-size:8pt;font-weight:600}
        QLabel#val{color:#1C344A;font-size:20pt;font-weight:650}
        QLabel#unit{color:#7A8EA1;font-size:8pt}
        QTabWidget::pane{border:1px solid #DCE5ED;background:white;border-radius:8px}
        QTabBar::tab{background:#E9EFF5;color:#61778B;padding:10px 18px;margin-right:3px;border-top-left-radius:5px;border-top-right-radius:5px}
        QTabBar::tab:selected{background:white;color:#167CB3;font-weight:650;border-bottom:2px solid #1685C5}
        QPushButton,QComboBox{background:white;border:1px solid #D1DDE8;color:#344C62;padding:8px 12px;border-radius:7px}
        QPushButton#primary{background:#167DB5;color:white;border:0;font-weight:600}
        """)
        central=QWidget(); root=QVBoxLayout(central); root.setContentsMargins(20,18,20,16); root.setSpacing(12)
        head=QHBoxLayout(); brand=QVBoxLayout(); t=QLabel("FALCON 9"); t.setObjectName("title")
        sub=QLabel("BLOCK 5  /  STARLINK MISSION  /  FIRST STAGE"); sub.setObjectName("sub")
        brand.addWidget(t); brand.addWidget(sub); head.addLayout(brand); head.addStretch()
        status=QLabel("●  READY"); status.setObjectName("status"); head.addWidget(status); root.addLayout(head)
        tabs=QTabWidget(); root.addWidget(tabs,1)
        mission=QWidget(); analysis=QWidget(); tabs.addTab(mission,"  Mission Control  "); tabs.addTab(analysis,"  Flight Analysis  ")
        ml=QVBoxLayout(mission); ml.setContentsMargins(12,12,12,12); ml.setSpacing(11)
        config=QFrame(); config.setObjectName("panel"); cl=QHBoxLayout(config); cl.setContentsMargins(12,8,12,8)
        for label in ["VEHICLE  Falcon 9 Block 5","STAGE  First stage","ENGINES  9 × Merlin 1D","TARGET  MECO"]:
            cl.addWidget(QLabel(label)); cl.addSpacing(15)
        cl.addStretch(); ml.addWidget(config)
        scenePanel=QFrame(); scenePanel.setObjectName("panel"); sl=QVBoxLayout(scenePanel); sl.setContentsMargins(12,8,12,8)
        sl.addWidget(QLabel("FLIGHT VISUALIZATION")); self.scene=Trajectory(); sl.addWidget(self.scene); ml.addWidget(scenePanel,2)
        ml.addWidget(QLabel("LIVE TELEMETRY")); grid=QGridLayout(); grid.setSpacing(9)
        self.metrics={}
        specs=[("Altitude","km"),("Velocity","m/s"),("Mach","—"),("Acceleration","m/s²"),("Vehicle mass","kg"),("Thrust","kN"),("Dynamic pressure","kPa"),("Mission time","s")]
        for i,(name,unit) in enumerate(specs):
            card=Metric(name,unit); grid.addWidget(card,i//4,i%4); self.metrics[name]=card
        ml.addLayout(grid)
        ctl=QHBoxLayout(); run=QPushButton("Run simulation"); run.setObjectName("primary"); run.clicked.connect(self.run_notice)
        reset=QPushButton("Reset"); reset.clicked.connect(self.reset); ctl.addWidget(run); ctl.addWidget(reset)
        speed=QComboBox(); speed.addItems(["Playback speed · 1×","Playback speed · 2×","Playback speed · 5×","Playback speed · 10×"]); speed.setEnabled(False); ctl.addWidget(speed); ctl.addStretch()
        ctl.addWidget(QLabel("MISSION EVENTS   Liftoff  ·  Max Q  ·  MECO")); ml.addLayout(ctl)
        al=QVBoxLayout(analysis); al.setContentsMargins(12,12,12,12)
        top=QHBoxLayout(); top.addWidget(QLabel("FLIGHT ANALYSIS")); top.addStretch()
        self.export=QPushButton("Export CSV"); self.export.clicked.connect(self.export_csv); self.export.setEnabled(False); top.addWidget(self.export); al.addLayout(top)
        plots=QTabWidget(); self.plotpanels={}
        for tab in ["Altitude","Velocity","Mach","Mass & Thrust","Aerodynamics"]:
            pane=Plot(); self.plotpanels[tab]=pane; plots.addTab(pane,tab)
        al.addWidget(plots,1)
        al.addWidget(QLabel("Plots display numerical output from the simulation; no sample values are fabricated."))
        root.addWidget(QLabel("Orbital Mechanics Project · Flight dynamics simulation")); self.setCentralWidget(central)
    def run_notice(self):
        QMessageBox.information(self,"Simulation not connected","The GUI is ready, but ascent simulation modules are not implemented yet. Connect the solver when its output is available.")
    def reset(self):
        self.results=None; self.scene.set_points([])
        for m in self.metrics.values(): m.set_value("—")
        for p in self.plotpanels.values(): p.empty()
        self.export.setEnabled(False)
    def load_results(self,data):
        """Integration interface; data arrays must be supplied by the actual solver."""
        self.results=data; t=data["time_s"]
        vals={"Altitude":f'{data["altitude_m"][-1]/1000:.2f}',"Velocity":f'{data["velocity_m_s"][-1]:.1f}',
              "Mach":f'{data["mach"][-1]:.2f}',"Acceleration":f'{data["acceleration_m_s2"][-1]:.2f}',
              "Vehicle mass":f'{data["mass_kg"][-1]:.0f}',"Thrust":f'{data["thrust_N"][-1]/1000:.1f}',
              "Dynamic pressure":f'{data["dynamic_pressure_Pa"][-1]/1000:.2f}',"Mission time":f'{t[-1]:.1f}'}
        for k,v in vals.items(): self.metrics[k].set_value(v)
        self.scene.set_points(data.get("trajectory_xy",[]))
        self.plotpanels["Altitude"].draw_data(t,[v/1000 for v in data["altitude_m"]],"Altitude vs Time","Altitude (km)")
        self.plotpanels["Velocity"].draw_data(t,data["velocity_m_s"],"Velocity vs Time","Velocity (m/s)")
        self.plotpanels["Mach"].draw_data(t,data["mach"],"Mach vs Time","Mach")
        self.plotpanels["Mass & Thrust"].draw_data(t,data["mass_kg"],"Mass vs Time","Mass (kg)")
        self.plotpanels["Aerodynamics"].draw_data(t,data["dynamic_pressure_Pa"],"Dynamic Pressure vs Time","Dynamic pressure (Pa)")
        self.export.setEnabled(True)
    def export_csv(self):
        if not self.results:return
        file,_=QFileDialog.getSaveFileName(self,"Export flight data","falcon9_results.csv","CSV (*.csv)")
        if not file:return
        cols={k:v for k,v in self.results.items() if isinstance(v,(list,tuple))}
        with open(file,"w",newline="",encoding="utf-8") as f:
            writer=csv.writer(f); writer.writerow(cols.keys()); writer.writerows(zip(*cols.values()))
        QMessageBox.information(self,"Export complete",f"Saved to:\n{file}")

def main():
    from PySide6.QtWidgets import QApplication
    app=QApplication([]); app.setStyle("Fusion"); win=MainWindow(); win.show(); app.exec()
if __name__=="__main__": main()
