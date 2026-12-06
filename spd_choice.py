"""Das Wahlmodell: aus Zeitstempeln die Raten der drei Kundentypen schätzen und damit das beste y im Modell bestimmen.

Annahme des Modells: alle Typen kommen mit KONSTANTER Rate über die Buchungszeit [0, 1] an. Solange billig offen ist (Zeit tau_o), sind die billigen
Verkäufe L + F und die teuren H. Danach, solange Platz ist (Zeit tau_c), sind die teuren Verkäufe F + H. Daraus
    H = teure Verkäufe (offen) / tau_o,   L + F = billige Verkäufe / tau_o,   F + H = teure Verkäufe (zu) / tau_c,
F auf [0, L + F] begrenzt. Ohne beide Phasen ist F nicht von L und H zu trennen („nicht bestimmbar“); dann probiert die Regel:
ohne genug offene Zeit ein Slot weniger Schutz (billig öffnen), ohne genug geschlossene Zeit ein Slot mehr (billig früher schließen).
„Genug“: über alle Abfahrten zusammen mindestens tau_min Buchungszeiten. Die Demo benutzt den auf getrennten Aufgaben gewählten Wert (spd_raster, 5);
TAU_MIN = 0,5 ist nur der Voreinstellungswert dieser Funktionen."""

from dataclasses import dataclass

import numpy as np

from spd_formel import erloes_formel

TAU_MIN = 0.5


@dataclass(frozen=True)
class Raten:
    L: np.ndarray
    F: np.ndarray
    H: np.ndarray
    offen_ok: np.ndarray        # genug Zeit mit offener billiger Klasse gesehen
    zu_ok: np.ndarray           # genug Zeit nach dem Schließen gesehen

    @property
    def bestimmbar(self) -> np.ndarray:
        return self.offen_ok & self.zu_ok


def raten_aus_zeiten(billig, teuer_offen, teuer_zu, tau_o, tau_c, tau_min: float = TAU_MIN) -> Raten:
    """Summen über alle bisherigen Abfahrten (je Lauf) -> geschätzte erwartete Anfragen je Abfahrt."""
    billig, teuer_offen, teuer_zu, tau_o, tau_c = (np.atleast_1d(np.asarray(x, dtype=float)) for x in (billig, teuer_offen, teuer_zu, tau_o, tau_c))
    offen_ok = tau_o >= tau_min - 1e-12
    zu_ok = tau_c >= tau_min - 1e-12
    to = np.maximum(tau_o, 1e-12)
    H = np.where(offen_ok, teuer_offen / to, 0.0)
    LF = np.where(offen_ok, billig / to, 0.0)
    FH = np.where(zu_ok, teuer_zu / np.maximum(tau_c, 1e-12), 0.0)
    F = np.where(offen_ok & zu_ok, np.clip(FH - H, 0.0, LF), 0.0)
    return Raten(LF - F, F, H, offen_ok, zu_ok)


def bestes_y_im_modell(C: int, preis: float, L, F, H) -> np.ndarray:
    """argmax des erwarteten Erlöses bei konstanten Raten (bei Gleichstand das kleinste y), je Lauf."""
    return np.argmax(erloes_formel(C, preis, L, F, H), axis=1)
