import sys, math
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel, QStackedWidget, QSizePolicy
from PySide6.QtGui import QPixmap, QFont, QIcon, QPainter, QColor, QPen, QBrush, QPainterPath
from PySide6.QtCore import Qt, QSize, QTimer, QPointF
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure



CONTINENTS = [
    [(-0.70,-0.55),(-0.52,-0.72),(-0.30,-0.70),(-0.15,-0.55),(-0.18,-0.30),(-0.35,-0.15),(-0.55,-0.20),(-0.65,-0.38)], # Amérique du Sud
    [(-0.38,-0.08),(-0.18,-0.14),(-0.10, 0.08),(-0.16, 0.38),(-0.28, 0.65),(-0.44, 0.56),(-0.48, 0.28),(-0.40, 0.02)], # Amérique du Nord
    [( 0.06,-0.72),( 0.20,-0.68),( 0.28,-0.52),( 0.16,-0.44),( 0.06,-0.50)], # Afrique
    [( 0.04,-0.44),( 0.28,-0.50),( 0.44,-0.28),( 0.46, 0.08),( 0.30, 0.48),( 0.10, 0.64),(-0.04, 0.46),( 0.00, 0.14),(-0.04,-0.16)], # Europe & Asie
    [( 0.20,-0.70),( 0.60,-0.64),( 0.84,-0.44),( 0.86,-0.16),( 0.70, 0.10),( 0.46, 0.18),( 0.30, 0.00),( 0.26,-0.24),( 0.16,-0.46),( 0.28,-0.54)], # Asie-Pacifique
    [( 0.50, 0.24),( 0.72, 0.18),( 0.84, 0.38),( 0.72, 0.56),( 0.52, 0.60),( 0.44, 0.44)], # Australie
]

ANNEES = [1980, 1990, 2000, 2010, 2020, 2030, 2040, 2050, 2060, 2070, 2080, 2090, 2100]

MODES = {
    "faible": {
        "label": "Faible", "color": "#1D9E75", "color_montee": "#1a9e4f", "color_temp": "#1D9E75",
        "montee": [0, 0.02, 0.04, 0.07, 0.10, 0.13, 0.18, 0.22, 0.27, 0.31, 0.36, 0.40, 0.45],
        "temp":   [0.3, 0.5, 0.8, 1.7, 2.2, 2.5, 2.8, 3.0, 3.1, 3.2, 3.3, 3.4, 3.45],
        "ylim": 4.7, "titre": "Scénario faible — émissions réduites",
    },
    "moyen": {
        "label": "Moyen", "color": "#BA7517", "color_montee": "#BA7517", "color_temp": "#c2bc10",
        "montee": [0, 0.02, 0.04, 0.07, 0.10, 0.14, 0.20, 0.26, 0.33, 0.42, 0.52, 0.57, 0.63],
        "temp":   [0.3, 0.5, 0.8, 1.7, 2.2, 2.5, 2.8, 3.0, 3.3, 3.5, 3.8, 4.0, 4.1],
        "ylim": 4.7, "titre": "Scénario moyen — émissions modérées",
    },
    "eleve": {
        "label": "Élevé", "color": "#E24B4A", "color_montee": "#E24B4A", "color_temp": "#ff8c00",
        "montee": [0, 0.02, 0.04, 0.07, 0.10, 0.15, 0.22, 0.30, 0.40, 0.52, 0.65, 0.73, 0.80],
        "temp":   [0.3, 0.5, 0.8, 1.7, 2.2, 2.6, 3.0, 3.6, 4.0, 4.4, 4.7, 4.9, 5.1],
        "ylim": 6.0, "titre": "Scénario élevé — émissions fortes",
    },
}

TICKS_PAR_DECENNIE = 120
TICKS_TOTAL = TICKS_PAR_DECENNIE * 12
GRAPH_REFRESH = 18



def lerp(a, b, t): return a + (b - a) * t

def interp_mode(mode_id, df):
    m = MODES[mode_id]
    df = min(df, 12.0)
    idx = min(int(df), 11)
    f = df - idx
    return lerp(m["montee"][idx], m["montee"][idx+1], f), lerp(m["temp"][idx], m["temp"][idx+1], f)

def style_btn(color, active):
    bg, fg = (color, "#fff") if active else ("transparent", color)
    return f"QPushButton {{ background:{bg}; color:{fg}; border:1.5px solid {color}; border-radius:6px; font-size:12px; font-weight:bold; }} QPushButton:hover {{ background:{color}33; }}"


# Graphique matplotlib


class GraphWidget(FigureCanvasQTAgg):
    def __init__(self):
        fig = Figure(facecolor='#1a1728')
        super().__init__(fig)
        self.ax = fig.add_subplot(111)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._mode = "moyen"
        self._init_axes()

    def _init_axes(self):
        m = MODES[self._mode]
        self.ax.clear()
        self.ax.set_facecolor('#100e1a')
        # Projections complètes en pointillés
        self.ax.plot(ANNEES, m["montee"], color=m["color_montee"], linestyle='--', alpha=0.22, linewidth=1.2)
        self.ax.plot(ANNEES, m["temp"], color=m["color_temp"], linestyle='--', alpha=0.22, linewidth=1.2)
        # Lignes animées (vides au départ)
        self.l_montee, = self.ax.plot([], [], color=m["color_montee"], linewidth=2, label="Montée des eaux (m)")
        self.l_temp, = self.ax.plot([], [], color=m["color_temp"], linewidth=2, label="Température (°C)")
        # Repère année courante
        self.vline = self.ax.axvline(1980, color='white', alpha=0.30, linewidth=1.2, linestyle=':')
        self.ax.grid(True, color='#1c1a2b', linewidth=0.8)
        self.ax.set_title(m["titre"], color='#c1becf', fontsize=10, pad=8)
        self.ax.set_xlim(1977, 2103)
        self.ax.set_ylim(-0.3, m["ylim"])
        self.ax.legend(facecolor='#1a1728', labelcolor='#c1becf', edgecolor='#444', fontsize=8)
        self.ax.tick_params(colors='#c1becf', labelsize=8)
        for sp in self.ax.spines.values(): sp.set_edgecolor('#444')
        self.draw()

    def set_mode(self, mid):
        self._mode = mid
        self._init_axes()

    def update_progress(self, df):
        m = MODES[self._mode]
        cur = 1980 + df * 10
        yrs, mons, temps = [], [], []
        for i, yr in enumerate(ANNEES):
            if (yr - 1980) / 10 <= df:
                yrs.append(yr); mons.append(m["montee"][i]); temps.append(m["temp"][i])
        mon_c, tmp_c = interp_mode(self._mode, df)
        if not yrs or yrs[-1] < cur - 0.05:
            yrs.append(cur); mons.append(mon_c); temps.append(tmp_c)
        self.l_montee.set_data(yrs, mons)
        self.l_temp.set_data(yrs, temps)
        self.vline.set_xdata([cur, cur])
        self.draw_idle()


# Planète


class PlanetWidget(QWidget):
    MAX_MONTEE = 0.85

    def __init__(self):
        super().__init__()
        self.mode_id = "moyen"
        self.df = 0.0
        self.wave_tick = 0

    def set_mode(self, mid):
        self.mode_id = mid; self.df = 0.0; self.wave_tick = 0

    def refresh(self, df, wave_tick):
        self.df = df; self.wave_tick = wave_tick; self.update()

    def paintEvent(self, event):
        montee, t = interp_mode(self.mode_id, self.df)
        progress = min(montee / self.MAX_MONTEE, 1.0) * 0.75

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        S = min(self.width(), self.height())
        cx, cy = S // 2, S // 2
        R = S // 2 - 14

        # Clipping circulaire
        clip = QPainterPath()
        clip.addEllipse(cx - R, cy - R, R * 2, R * 2)
        painter.setClipPath(clip)

        # Fond océan
        painter.fillPath(clip, QColor(20, 50, 200, int(max(255 - t * 28, 110))))

        # Continents
        land_color = QColor(50, int(80 + progress * 45), 35)
        for pts in CONTINENTS:
            p = QPainterPath()
            p.moveTo(cx + pts[0][0] * R, cy + pts[0][1] * R)
            for dx, dy in pts[1:]: p.lineTo(cx + dx * R, cy + dy * R)
            p.closeSubpath()
            painter.fillPath(p, land_color)

        # Montée des eaux
        sea_level = cy + R - progress * R * 2
        painter.fillRect(cx - R, int(sea_level), R * 2, int(cy + R - sea_level),
                         QColor(25, 80, int(max(160 - t * 20, 65)), int((0.50 + progress * 0.35) * 255)))

        # Vagues animées
        if progress > 0.02:
            painter.setPen(QPen(QColor(120, 210, 255, 80), 1.5))
            for w in range(3):
                wy = sea_level - 3 + w * 5 + (self.wave_tick * 0.4 % 5)
                if cy - R < wy < cy + R:
                    path = QPainterPath()
                    for i, x in enumerate(range(cx - R, cx + R, 3)):
                        y_w = wy + math.sin((x + self.wave_tick * 0.6) * 0.15) * 2.5
                        if i == 0: path.moveTo(x, y_w)
                        else: path.lineTo(x, y_w)
                    painter.drawPath(path)

        # Calotte glaciaire
        ice_h = max(0.0, (0.75 - progress) / 0.75 * 0.38)
        if ice_h > 0.02:
            painter.setBrush(QBrush(QColor(225, 242, 255, int(min(ice_h * 4, 1.0) * 220))))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(cx, cy - R + ice_h * R * 0.025), R * 0.80, R * ice_h * 0.95)
            painter.drawEllipse(QPointF(cx, cy + R - ice_h * R * 0.025), R * 0.80, R * ice_h * 0.72)

        # Brume de chaleur
        if t > 2.0:
            painter.fillPath(clip, QColor(200, 130, 50, int(min((t - 2.0) / 3.5, 1.0) * 48)))

        painter.setClipping(False)

        # Contour + halo
        painter.setPen(QPen(QColor(100, 180, 255, 40), 1.5))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(cx - R, cy - R, R * 2, R * 2)
        if t > 1.5:
            painter.setPen(QPen(QColor(255, 150, 50, int(min((t - 1.5) / 4.0, 1.0) * 55)), 7))
            painter.drawEllipse(cx - R - 4, cy - R - 4, (R + 4) * 2, (R + 4) * 2)

        # Texte : année et valeurs courantes
        painter.setPen(QColor(230, 230, 245))
        painter.setFont(QFont("Monospace", 14, QFont.Bold))
        painter.drawText(cx - R + 12, cy - R + 28, f"{int(1980 + self.df * 10)}")
        painter.setFont(QFont("Monospace", 9))
        painter.setPen(QColor(190, 210, 230))
        painter.drawText(cx - R + 12, cy - R + 46, f"+{montee:.2f} m   |   +{t:.2f} °C")


class SimulationPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet("background:#0d1117;")
        self._mode = "moyen"
        self._sim_tick = 0
        self._wave_tick = 0
        self._running = False

        layout_sim = QVBoxLayout(self)
        layout_sim.setContentsMargins(12, 12, 12, 12)
        layout_sim.setSpacing(10)

        # Zone centrale : planète + graphique
        zone_centrale = QHBoxLayout()
        zone_centrale.setSpacing(12)
        self.planet = PlanetWidget()
        self.planet.setFixedSize(490, 490)
        zone_centrale.addWidget(self.planet, stretch=0, alignment=Qt.AlignCenter)
        self.graph = GraphWidget()
        zone_centrale.addWidget(self.graph, stretch=1)
        layout_sim.addLayout(zone_centrale, stretch=1)

        # Boutons scénarios + restart + retour menu
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btns = {}
        for mid, m in MODES.items():
            btn = QPushButton(m["label"])
            btn.setFixedSize(110, 34)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet(style_btn(m["color"], False))
            btn.clicked.connect(lambda _, s=mid: self._set_mode(s))
            self.btns[mid] = btn
            btn_row.addWidget(btn)

        btn_row.addSpacing(20)
        self.btn_restart = QPushButton("Restart")
        self.btn_restart.setFixedSize(100, 34)
        self.btn_restart.setCursor(Qt.PointingHandCursor)
        self.btn_restart.setStyleSheet("QPushButton { background:transparent; color:#888; border:1.5px solid #555; border-radius:6px; font-size:12px; } QPushButton:hover { background:#ffffff15; color:#bbb; }")
        self.btn_restart.clicked.connect(self._restart)
        btn_row.addWidget(self.btn_restart)

        btn_row.addSpacing(20)
        self.btn_menu = QPushButton("Menu")
        self.btn_menu.setFixedSize(100, 34)
        self.btn_menu.setCursor(Qt.PointingHandCursor)
        self.btn_menu.setStyleSheet("QPushButton { background:transparent; color:#aaa; border:1.5px solid #666; border-radius:6px; font-size:12px; } QPushButton:hover { background:#ffffff15; color:#fff; }")
        btn_row.addWidget(self.btn_menu)
        btn_row.addStretch()
        layout_sim.addLayout(btn_row)

        # Timer 60 fps
        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self._on_tick)

    def demarrer(self, mode):
        self._set_mode(mode)
        if not self.timer.isActive(): self.timer.start()

    def arreter(self):
        self.timer.stop()

    def _on_tick(self):
        self._wave_tick += 1
        if self._running:
            self._sim_tick += 1
            df = self._sim_tick / TICKS_PAR_DECENNIE
            self.planet.refresh(df, self._wave_tick)
            if self._sim_tick % GRAPH_REFRESH == 0: self.graph.update_progress(df)
            if self._sim_tick >= TICKS_TOTAL:
                self._running = False
                self.graph.update_progress(12.0)
        else:
            self.planet.refresh(min(self._sim_tick / TICKS_PAR_DECENNIE, 12.0), self._wave_tick)

    def _set_mode(self, mid):
        self._mode = mid
        for s, btn in self.btns.items(): btn.setStyleSheet(style_btn(MODES[s]["color"], s == mid))
        self._restart()

    def _restart(self):
        self._sim_tick = 0; self._wave_tick = 0; self._running = True
        self.planet.set_mode(self._mode)
        self.graph.set_mode(self._mode)


# Côté de Mikael
# Création de l'application
class MegaEarthsimulation(QMainWindow):

    def __init__(self):
        super().__init__()
        self.pages = QStackedWidget()


# Accueil de l'utilisateur, description du projet
        print("""

          BIENVENUE DANS MEGA EARTH SIMULATION

Vous allez pouvoir explorer et visualiser :
--> L'évolution de la température moyenne mondiale de 1980 à 2100
--> La montée du niveau des mers liée à la fonte des glaces
--> L'impact des Gaz à Effet de Serre (GES) sur notre planète

Choisissez un scénario d'émissions :
- Faible émission --> Optimiste
- Émission réaliste --> Réaliste
- Forte émission --> Pessimiste

Observez en direct l'évolution de la Terre selon les différents contextes grâce à une animation et un graphe !

--> Si vous vous posez des questions sur ces phénomènes scientifiques, vous pourrez accéder à notre Wiki pour obtenir plus d'informations et de connaissances scientifiques !

Développé par :
- Mikael --> Interface graphique, Wiki, décoration & architecture (assimilation des différentes pages) ; PySide6 & sys
- Luna --> Collecte de données climatiques et graphiques (réchauffement climatique & montée des eaux) ; matplotlib
- Mehdi --> Animation 3D de la Terre (montée des eaux incluse) & architecture (intégration des graphiques fournis par Luna dans la page de simulation) ; PySide6 & sys

Commencez en cliquant sur une icône pour lancer le scénario correspondant.

""")


#1ère page : Accueil


# Création de la fenêtre simple (modulable)
        self.setWindowTitle("Mega_Earth_Simulation")
        self.resize(400, 400)

# Mise en place de la première layout
        self.page_accueil = QWidget()

        button_effet = """
            QPushButton { background:#1e2a44; color:white; border:2px solid #334466; border-radius:8px; padding:10px; }
            QPushButton:hover { background:#2a4066; border-color:#00ccff; }
        """

        icone_effet = "QPushButton { background:transparent; border:none; } QPushButton:hover { background:#ffffff12; border-radius:10px; }"
        wiki_texte_effect = "QLabel { background:#303030; color:white; border:2px solid #FFFFFF; border-radius:8px; padding:2px; }"

        self.page_accueil.setStyleSheet("QWidget { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #000000, stop:0.5 #0b132b, stop:1 #1c2541); }")
        intro_layout = QVBoxLayout(self.page_accueil)
        intro_layout.setContentsMargins(20, 20, 20, 20)
        intro_layout.setSpacing(30)
        intro_layout.setAlignment(Qt.AlignHCenter | Qt.AlignTop)

# Création du layout : Titre
        self.titre1 = QLabel("Mega Earth Simulation")
        self.titre1.setAlignment(Qt.AlignHCenter)

# Création du layout : Sous-titre
        self.sous_titre1 = QLabel("Simulation scientifique de l'évolution climatique")
        self.sous_titre1.setAlignment(Qt.AlignHCenter)

# Mise en place de la seconde layout
        iconne_layout = QHBoxLayout()
        iconne_layout.setAlignment(Qt.AlignHCenter)

# Génération des images
        self.pix1 = QPixmap("lowEE.png")
        self.pix2 = QPixmap("midEE.png")
        self.pix3 = QPixmap("highEEE.png")

# Création des icônes cliquables : low / mid / high émission
        self.iconne_faible_emission = QPushButton()
        self.iconne_faible_emission.setIcon(QIcon(self.pix1))
        self.iconne_faible_emission.setIconSize(QSize(160, 160))
        self.iconne_faible_emission.setStyleSheet(icone_effet)
        self.iconne_faible_emission.setCursor(Qt.PointingHandCursor)
        self.iconne_faible_emission.clicked.connect(lambda: self.lancer_simulation("faible"))

        self.icon2 = QPushButton()
        self.icon2.setIcon(QIcon(self.pix2))
        self.icon2.setIconSize(QSize(160, 160))
        self.icon2.setStyleSheet(icone_effet)
        self.icon2.setCursor(Qt.PointingHandCursor)
        self.icon2.clicked.connect(lambda: self.lancer_simulation("moyen"))

        self.icon3 = QPushButton()
        self.icon3.setIcon(QIcon(self.pix3))
        self.icon3.setIconSize(QSize(160, 160))
        self.icon3.setStyleSheet(icone_effet)
        self.icon3.setCursor(Qt.PointingHandCursor)
        self.icon3.clicked.connect(lambda: self.lancer_simulation("eleve"))

# Création du raccourci Wiki
        iconne2_layout = QHBoxLayout()
        iconne2_layout.setAlignment(Qt.AlignBottom | Qt.AlignRight)
        self.pix4 = QPixmap("wikiEE.png")
        self.icon4 = QPushButton()
        self.icon4.setIcon(QIcon(self.pix4))
        self.icon4.clicked.connect(self.changement_wiki)


# 2nd page : Wiki


# Menu Wiki
        self.wiki = QWidget()
        self.wiki.setStyleSheet("background-color: black;")
        intro2wiki_layout = QVBoxLayout(self.wiki)
        intro2wiki_layout.setContentsMargins(10, 10, 10, 10)
        intro2wiki_layout.setSpacing(15)
        intro2wiki_layout.setAlignment(Qt.AlignHCenter | Qt.AlignTop)

        self.titre2wiki = QLabel("Wiki of Mega Earth Simulation")
        self.titre2wiki.setStyleSheet("color: white;")
        self.titre2wiki.setAlignment(Qt.AlignHCenter)

        self.sous_titre2wiki = QLabel("""Bienvenue dans notre wiki !
        Vous pourrez y apprendre les phénomènes scientifiques et naturels suivants :
        Le réchauffement climatique et la montée des eaux.""")
        self.sous_titre2wiki.setStyleSheet(wiki_texte_effect)
        self.sous_titre2wiki.setAlignment(Qt.AlignHCenter)

        signaux = QVBoxLayout()
        signaux.setAlignment(Qt.AlignHCenter)
        self.evoclima = QPushButton("Réchauffement climatique")
        self.evoclima.setStyleSheet(button_effet)
        self.evoclima.clicked.connect(self.outputTempWiki)

        self.evoaux = QPushButton("Montée des eaux")
        self.evoaux.setStyleSheet(button_effet)
        self.evoaux.clicked.connect(self.outputEauxWiki)

        self.Rmenu = QPushButton("Retour au menu")
        self.Rmenu.setStyleSheet(button_effet)
        self.Rmenu.clicked.connect(self.outputRMenu)


# Page Wiki sur le réchauffement climatique
        self.rc = QWidget()
        self.rc.setStyleSheet("background-color: black;")
        intro3wiki_layout = QVBoxLayout(self.rc)
        intro3wiki_layout.setContentsMargins(10, 10, 10, 10)
        intro3wiki_layout.setAlignment(Qt.AlignHCenter | Qt.AlignTop)

        self.titre3wiki = QLabel("Réchauffement climatique")
        self.titre3wiki.setStyleSheet("color: white;")
        self.titre3wiki.setAlignment(Qt.AlignHCenter)

        self.sous_titre3wiki = QLabel("""
Le réchauffement climatique désigne l'augmentation observée et durable de la température moyenne
de la surface terrestre et de l'atmosphère depuis la fin du XIXe siècle. Selon les données
des rapports du GIEC (Groupe d'experts intergouvernemental sur l'évolution du climat),
la température moyenne mondiale a augmenté d'environ 1,1 à 1,2 °C depuis l'ère
préindustrielle (période 1850–1900), avec une accélération marquée depuis les années 1970.

Ce phénomène est principalement attribué aux activités humaines, en particulier à l'augmentation
des concentrations de gaz à effet de serre dans l'atmosphère.
Le dioxyde de carbone (CO₂), dont la concentration est passée d'environ 280 ppm au XIXe siècle
à plus de 420 ppm au début des années 2020, constitue le
principal facteur du déséquilibre radiatif. Le méthane (CH₄) et le protoxyde d'azote (N₂O)
contribuent également de manière significative.

L'augmentation de ces gaz renforce l'effet de serre naturel, entraînant une accumulation de
chaleur dans le système climatique terrestre.
Les principales sources d'émissions sont la combustion des énergies fossiles, la déforestation
et certaines activités industrielles et agricoles.

Les observations instrumentales montrent une hausse continue des températures depuis
la secondemoitié du XXe siècle.
Les années les plus chaudes jamais enregistrées se situent toutes après 2010, ce qui confirme
une tendance à l'accélération du réchauffement.

Source : https://fr.wikipedia.org/wiki/Changement_climatique
            """)
        self.sous_titre3wiki.setStyleSheet(wiki_texte_effect)
        self.sous_titre3wiki.setAlignment(Qt.AlignHCenter)

        self.pix5 = QPixmap("homeEE.png")
        self.icon5 = QPushButton()
        self.icon5.setIcon(QIcon(self.pix5))
        self.icon5.setStyleSheet(button_effet)
        self.icon5.clicked.connect(self.changement_2wiki)


# Page Wiki sur la montée des eaux
        self.mde = QWidget()
        self.mde.setStyleSheet("background-color: black;")
        intro4wiki_layout = QVBoxLayout(self.mde)
        intro4wiki_layout.setContentsMargins(10, 10, 10, 10)
        intro4wiki_layout.setAlignment(Qt.AlignHCenter | Qt.AlignTop)

        self.titre4wiki = QLabel("Montée des eaux")
        self.titre4wiki.setStyleSheet("color: white;")
        self.titre4wiki.setAlignment(Qt.AlignHCenter)

        self.sous_titre4wiki = QLabel("""
La montée des eaux, ou élévation du niveau moyen des océans, correspond à l'augmentation
progressive du niveau des mers observée à l'échelle mondiale depuis le début du XXe siècle.
Les mesures satellitaires disponibles depuis 1993 indiquent une hausse moyenne d'environ
3,3 millimètres par an, avec une tendance à l'accélération au cours des dernières décennies.

Ce phénomène est directement lié au réchauffement climatique. Il s'explique principalement par
deux mécanismes physiques : la fonte des glaces continentales,
notammentau Groenlandet en Antarctique, et la dilatation thermique de l'eau des océans,
qui augmente de volume lorsqu'elle se réchauffe.

La fonte des glaciers contribue à l'ajout d'eau dans les océans, tandis que le réchauffement des
masses océaniques entraîne une expansion thermique progressive. Ces deux processus combinés
conduisent à une élévation continue du niveau marin.

Les impacts de cette élévation se manifestent par une augmentation du risque de submersion
des zones côtières basses, une accélération de l'érosion littorale et une intrusion saline dans
certaines nappes phréatiques et terres agricoles. Les projections du GIEC estiment que le niveau
moyen des mers pourrait s'élever de plusieurs dizaines de centimètres d'ici 2100,
selon les scénarios d'émissions de gaz à effet de serre.

Source : https://fr.wikipedia.org/wiki/%C3%89l%C3%A9vation_du_niveau_de_la_mer
        """)
        self.sous_titre4wiki.setStyleSheet(wiki_texte_effect)
        self.sous_titre4wiki.setAlignment(Qt.AlignHCenter)

        self.pix6 = QPixmap("homeEE.png")
        self.icon6 = QPushButton()
        self.icon6.setIcon(QIcon(self.pix6))
        self.icon6.setStyleSheet(button_effet)
        self.icon6.clicked.connect(self.changement_2wiki)


# 3ème page : Simulation
        self.page_sim = SimulationPage()
        self.page_sim.btn_menu.clicked.connect(self.retour_menu_depuis_sim)

# Mise en page des layouts (1ère page)
        intro_layout.addWidget(self.titre1)
        intro_layout.addWidget(self.sous_titre1)
        intro_layout.addSpacing(50)
        iconne_layout.addWidget(self.iconne_faible_emission)
        iconne_layout.addWidget(self.icon2)
        iconne_layout.addWidget(self.icon3)
        iconne2_layout.addWidget(self.icon4)
        intro_layout.addLayout(iconne_layout)
        intro_layout.addStretch(1)
        intro_layout.addLayout(iconne2_layout)

# Mise en page des layouts (2ème page)
        intro2wiki_layout.addWidget(self.titre2wiki)
        intro2wiki_layout.addWidget(self.sous_titre2wiki)
        intro2wiki_layout.addSpacing(30)
        signaux.addWidget(self.evoclima)
        signaux.addWidget(self.evoaux)
        signaux.addWidget(self.Rmenu)
        intro2wiki_layout.addLayout(signaux)

        intro3wiki_layout.addWidget(self.titre3wiki)
        intro3wiki_layout.addWidget(self.sous_titre3wiki)
        intro3wiki_layout.addWidget(self.icon5)

        intro4wiki_layout.addWidget(self.titre4wiki)
        intro4wiki_layout.addWidget(self.sous_titre4wiki)
        intro4wiki_layout.addWidget(self.icon6)

# Architecture finale
        self.pages.addWidget(self.page_accueil)   
        self.pages.addWidget(self.wiki)            
        self.pages.addWidget(self.rc)              
        self.pages.addWidget(self.mde)             
        self.pages.addWidget(self.page_sim)
        self.setCentralWidget(self.pages)


# Les Slots : Wiki

# Passage Menu --> Wiki
    def changement_wiki(self):
        print("""

        Bouton "Wiki" cliqué ! Passage à la page Wiki...
 
        """)
        self.pages.setCurrentIndex(1)

# Passage informations (température & eaux) --> Wiki
    def changement_2wiki(self):
        self.pages.setCurrentIndex(1)

# Passage Wiki --> informations (température)
    def outputTempWiki(self):
        self.pages.setCurrentIndex(2)

# Passage Wiki --> informations (eaux)
    def outputEauxWiki(self):
        self.pages.setCurrentIndex(3)

# Passage Wiki --> Menu
    def outputRMenu(self):
        print("""

        Bouton "Retour menu" cliqué ! Passage à la page Menu...
 
        """)
        self.pages.setCurrentIndex(0)


# Les Slots : Simulation

# Passage Menu --> Simulation avec le scénario choisi
    def lancer_simulation(self, mode):
        print("""

        Scénario lancé ! Passage à la page Simulation...
 
        """)
        self.page_sim.demarrer(mode)
        self.pages.setCurrentIndex(4)

# Passage Simulation --> Menu
    def retour_menu_depuis_sim(self):
        self.page_sim.arreter()
        self.pages.setCurrentIndex(0)



    def resizeEvent(self, event):
        super().resizeEvent(event)
        w = self.width()

        # Titres
        titre_size = int(w * 0.045)
        self.titre1.setFont(QFont("Arial", titre_size, QFont.Bold))
        self.titre2wiki.setFont(QFont("Arial", titre_size, QFont.Bold))

        # Sous-titres
        sous_titre_size = int(w * 0.02)
        self.sous_titre1.setFont(QFont("Arial", sous_titre_size))
        self.sous_titre2wiki.setFont(QFont("Arial", int(w * 0.02)))

        # Icônes scénarios (maintenant QPushButton)
        icon_taille = int(w * 0.15)
        self.iconne_faible_emission.setIconSize(QSize(icon_taille, icon_taille))
        self.icon2.setIconSize(QSize(icon_taille, icon_taille))
        self.icon3.setIconSize(QSize(icon_taille, icon_taille))

        # Boutons raccourcis
        wiki_taille = int(w * 0.030)
        self.icon4.setIconSize(QSize(wiki_taille, wiki_taille))
        self.icon5.setIconSize(QSize(wiki_taille, wiki_taille))
        self.icon6.setIconSize(QSize(wiki_taille, wiki_taille))

        # Boutons Wiki
        signaux_taille = int(w * 0.03)
        self.evoclima.setFont(QFont("Arial", signaux_taille, QFont.Bold))
        self.evoaux.setFont(QFont("Arial", signaux_taille, QFont.Bold))
        self.Rmenu.setFont(QFont("Arial", signaux_taille, QFont.Bold))

        # Textes Wiki
        sous_titreECOwiki_taille = int(w * 0.01)
        self.titre3wiki.setFont(QFont("Arial", titre_size, QFont.Bold))
        self.sous_titre3wiki.setFont(QFont("Arial", sous_titreECOwiki_taille))
        self.titre4wiki.setFont(QFont("Arial", titre_size, QFont.Bold))
        self.sous_titre4wiki.setFont(QFont("Arial", sous_titreECOwiki_taille))


# Lancement de la simulation
if __name__ == "__main__":
    app = QApplication(sys.argv)
    fenetre = MegaEarthsimulation()
    fenetre.show()
    sys.exit(app.exec())