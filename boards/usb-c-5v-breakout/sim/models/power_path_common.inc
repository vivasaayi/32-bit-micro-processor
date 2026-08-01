* Common board-level power path for USB-C 5 V breakout simulations.
*
* Required .param values are supplied by each testbench:
*   VSRC RCABLE LCABLE CIN ESR_IN COUT ESR_OUT EFUSE_RON EFUSE_ILIM
*   EFUSE_IREV EFUSE_DELAY EFUSE_RAMP ILOAD1 ILOAD2 TLOAD TSHORT RSHORT
*   VBACK RBACK TBACK

.include ../models/efuse_behavioral.lib

* USB-C source and approximate cable parasitics.
V_USB SRC 0 PULSE(0 {VSRC} 100u 1u 1u 100m 200m)
R_CABLE SRC CABLE_R {RCABLE}
L_CABLE CABLE_R CABLE_L {LCABLE}
V_SENSE_USB CABLE_L VBUS_RAW 0

* Raw VBUS input capacitance and positive TVS approximation.
R_CIN VBUS_RAW CIN_NODE {ESR_IN}
C_CIN CIN_NODE 0 {CIN}
D_TVS 0 VBUS_RAW D_TVS_5V
.model D_TVS_5V D(BV=6.4 IBV=1m RS=80m CJO=500p)

* dV/dt ramp approximation. Tune EFUSE_RAMP after bench measurement or if a
* vendor eFuse model is substituted.
V_RAMP RAMP 0 PULSE(0 1 {EFUSE_DELAY} {EFUSE_RAMP} 1n 100m 200m)
V_SENSE_EFUSE VBUS_RAW EFUSE_IN 0
X_EFUSE EFUSE_IN VOUT_5V 0 RAMP EFUSE_FLT EFUSE_BEHAVIORAL params: RON={EFUSE_RON} ILIM={EFUSE_ILIM} IREV={EFUSE_IREV}
B_EFUSE_PWR EFUSE_PWR 0 V = { V(EFUSE_IN,VOUT_5V)*I(V_SENSE_EFUSE) }
R_EFUSE_PWR_LOAD EFUSE_PWR 0 1G

* Output capacitance at the protected 5 V rail.
R_COUT VOUT_5V COUT_NODE {ESR_OUT}
C_COUT COUT_NODE 0 {COUT}
R_BLEED VOUT_5V 0 10Meg

* Programmable current load. The tanh terms prevent unrealistic current draw
* from an unpowered rail during startup and avoid ideal discontinuities.
B_LOAD VOUT_5V 0 I = { (ILOAD1 + (ILOAD2-ILOAD1)*0.5*(1+tanh((time-TLOAD)/1u))) * tanh(V(VOUT_5V)/100m) }

* Optional short-circuit load.
B_SHORT VOUT_5V 0 I = { 0.5*(1+tanh((time-TSHORT)/1u))*V(VOUT_5V)/RSHORT }

* Optional backfeed source for reverse-current testing.
V_BACK BACK_SRC 0 PULSE(0 {VBACK} {TBACK} 1u 1u 100m 200m)
R_BACK BACK_SRC VOUT_5V {RBACK}
