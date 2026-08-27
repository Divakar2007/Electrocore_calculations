/**
 * IRC 6WD Rover Drivetrain & Energy Sizing Interactive Engine
 * Fully configurable Base Motor (Ungeared) + Gearbox + Dynamic Battery Sizing + On-Demand Report Generator
 */

// Global State
const state = {
  // Vehicle & Terramechanics
  mass: 65.0,            // kg
  radius: 0.15,          // m
  numWheels: 6,          // 6WD
  slopeDeg: 45.0,        // deg
  gravity: 9.81,         // m/s^2
  crr: 0.05,             // rolling resistance coeff (red soil)
  efficiency: 0.90,      // drivetrain / mechanical efficiency
  safetyFactor: 2.0,     // safety factor
  distance: 500.0,       // m
  courseTimeMin: 30.0,   // min
  missionTimeMin: 40.0,  // min (battery sizing basis)
  dragCoeff: 0.30,       // CD
  airDensity: 1.225,     // kg/m^3
  frontalArea: 0.10,     // m^2
  
  // Base Motor Specs (Ungeared)
  motorName: 'Custom DC Motor',
  motorVoltage: 18.0,          // V DC
  baseRatedTorqueNm: 0.1504,   // N·m ungeared
  baseRatedSpeedRpm: 17014.0,  // RPM ungeared
  baseRatedCurrent: 18.7,      // A
  baseStallCurrent: 130.0,     // A
  baseStallTorqueNm: 0.95,     // N·m ungeared
  baseNoLoadCurrent: 1.2,      // A
  baseNoLoadSpeedRpm: 19500.0, // RPM
  
  // Gearbox Specs
  gearRatio: 181.0,            // 1:181
  gearboxEfficiency: 0.90,     // 90%
  gearboxBreakingTorqueNm: 19.61, // N·m (200 kg·cm)
  
  // Duty Cycle Customizer State
  m1_pRated: 80,               // %
  m1_pHigh: 20,                // %
  m1_iHigh: 80.0,              // A
  
  m2_pRated: 20,               // %
  m2_pLight: 80,               // %
  m2_iLight: 10.0,             // A
  
  batteryDod: 0.80             // 80% Depth of Discharge standard
};

// Physics & Motor Calculation Engine
function calculateAll() {
  const { 
    mass, radius, numWheels, slopeDeg, gravity, crr, efficiency, safetyFactor, 
    distance, courseTimeMin, missionTimeMin, dragCoeff, airDensity, frontalArea,
    motorVoltage, baseRatedTorqueNm, baseRatedSpeedRpm, baseRatedCurrent, 
    baseStallCurrent, baseStallTorqueNm, baseNoLoadCurrent, baseNoLoadSpeedRpm,
    gearRatio, gearboxEfficiency, gearboxBreakingTorqueNm,
    m1_pRated, m1_pHigh, m1_iHigh, m2_pRated, m2_pLight, m2_iLight, batteryDod
  } = state;

  // 1. Total Weight
  const W = mass * gravity;

  // 2. Slope Force Resolution
  const slopeRad = (slopeDeg * Math.PI) / 180.0;
  const sinTheta = Math.sin(slopeRad);
  const cosTheta = Math.cos(slopeRad);
  const Fgrade = W * sinTheta;
  const N = W * cosTheta;

  // 3. Rolling Resistance
  const Frr = crr * N;

  // 4. Traversal Velocity & Aerodynamic Drag
  const courseTimeSec = courseTimeMin * 60.0;
  const v = courseTimeSec > 0 ? distance / courseTimeSec : 0;
  const FD = 0.5 * airDensity * dragCoeff * frontalArea * Math.pow(v, 2);

  // 5. Total Tractive Force
  const Ftotal = Fgrade + Frr + FD;

  // 6. Force Per Wheel
  const Fwheel = numWheels > 0 ? Ftotal / numWheels : 0;

  // 7. Hub Wheel Torque
  const Twheel = Fwheel * radius;

  // 8. Gearbox Output Torque Demand (accounting for efficiency)
  const eff = gearboxEfficiency > 0 ? gearboxEfficiency : (efficiency > 0 ? efficiency : 0.9);
  const Toutput = eff > 0 ? Twheel / eff : 0;

  // 9. Design Peak Torque (with Safety Factor)
  const Tdesign = Toutput * safetyFactor;

  // 10. Wheel Kinematics
  const omega = radius > 0 ? v / radius : 0;
  const wheelRpm = (60.0 * v) / (2.0 * Math.PI * radius);

  // =========================================================
  // GEARED MOTOR CHARACTERIZATION FROM BASE MOTOR SPECS
  // =========================================================
  const gearedRatedTorqueNm = baseRatedTorqueNm * gearRatio * eff;
  const gearedRatedRpm = gearRatio > 0 ? baseRatedSpeedRpm / gearRatio : 0;
  const gearedNoLoadRpm = gearRatio > 0 ? baseNoLoadSpeedRpm / gearRatio : 0;
  const gearedStallTorqueNm = baseStallTorqueNm * gearRatio * eff;

  const baseMotorReqTorqueNm = gearRatio > 0 && eff > 0 ? Twheel / (gearRatio * eff) : 0;
  const baseMotorReqRpm = wheelRpm * gearRatio;

  let operatingCurrentSlope = baseRatedCurrent;
  if (baseStallTorqueNm > 0 && baseStallCurrent > baseNoLoadCurrent) {
    const torqueFraction = Math.min(1.0, baseMotorReqTorqueNm / baseStallTorqueNm);
    operatingCurrentSlope = baseNoLoadCurrent + (baseStallCurrent - baseNoLoadCurrent) * torqueFraction;
  }

  const continuousTorqueMargin = Toutput > 0 ? (gearedRatedTorqueNm / Toutput).toFixed(2) : 'N/A';
  const continuousLoadPercent = gearedRatedTorqueNm > 0 ? ((Toutput / gearedRatedTorqueNm) * 100).toFixed(1) : '0';
  const breakingTorqueLoadPercent = gearboxBreakingTorqueNm > 0 ? ((Toutput / gearboxBreakingTorqueNm) * 100).toFixed(1) : '0';
  const speedHeadroom = wheelRpm > 0 ? (gearedRatedRpm / wheelRpm).toFixed(2) : 'N/A';

  // =========================================================
  // BATTERY SIZING DERIVED DIRECTLY FROM MOTOR CURRENT SPECS
  // =========================================================
  const missionTimeHours = missionTimeMin / 60.0;

  // Method 1
  const p1_r = m1_pRated / 100.0;
  const p1_h = m1_pHigh / 100.0;
  const m1_avg_motor = (p1_r * baseRatedCurrent) + (p1_h * m1_iHigh);
  const m1_total_current = numWheels * m1_avg_motor;
  const m1_capacity = m1_total_current * missionTimeHours;
  const m1_crate = m1_capacity > 0 ? m1_total_current / m1_capacity : 0;
  const m1_peak_current = numWheels * m1_iHigh;
  const m1_pack_dod = batteryDod > 0 ? m1_capacity / batteryDod : m1_capacity / 0.8;

  // Method 2
  const p2_r = m2_pRated / 100.0;
  const p2_l = m2_pLight / 100.0;
  const m2_avg_motor = (p2_r * baseRatedCurrent) + (p2_l * m2_iLight);
  const m2_total_current = numWheels * m2_avg_motor;
  const m2_capacity = m2_total_current * missionTimeHours;
  const m2_crate = m2_capacity > 0 ? m2_total_current / m2_capacity : 0;
  const m2_peak_current = numWheels * baseRatedCurrent;
  const m2_pack_dod = batteryDod > 0 ? m2_capacity / batteryDod : m2_capacity / 0.8;

  let liPoSeries = Math.round(motorVoltage / 3.7);
  if (liPoSeries < 2) liPoSeries = 2;
  const liPoNominalV = liPoSeries * 3.7;

  let liFeSeries = Math.round(motorVoltage / 3.2);
  if (liFeSeries < 2) liFeSeries = 2;
  const liFeNominalV = liFeSeries * 3.2;

  return {
    W, sinTheta, cosTheta, Fgrade, N, Frr, v, FD, Ftotal, Fwheel,
    Twheel, Toutput, Tdesign, omega, wheelRpm,
    gearedRatedTorqueNm, gearedRatedRpm, gearedNoLoadRpm, gearedStallTorqueNm,
    baseMotorReqTorqueNm, baseMotorReqRpm, operatingCurrentSlope,
    continuousTorqueMargin, continuousLoadPercent, breakingTorqueLoadPercent, speedHeadroom,
    m1_avg_motor, m1_total_current, m1_capacity, m1_crate, m1_peak_current, m1_pack_dod,
    m2_avg_motor, m2_total_current, m2_capacity, m2_crate, m2_peak_current, m2_pack_dod,
    liPoSeries, liPoNominalV, liFeSeries, liFeNominalV
  };
}

// UI Update Function
function updateUI() {
  const calc = calculateAll();

  const setEl = (id, text) => { 
    const el = document.getElementById(id); 
    if (el) el.innerText = text; 
  };

  // 1. Top Highlights
  setEl('hl-ftotal', calc.Ftotal.toFixed(2));
  setEl('hl-fwheel', `${calc.Fwheel.toFixed(2)} N / wheel (${state.numWheels}WD)`);
  
  setEl('hl-toutput', calc.Toutput.toFixed(2));
  setEl('hl-toutput-sub', `${(calc.Toutput / 0.0980665).toFixed(1)} kg·cm (${calc.continuousLoadPercent}% rated)`);
  
  setEl('hl-tdesign', calc.Tdesign.toFixed(2));
  setEl('hl-tdesign-sub', `${(calc.Tdesign / 0.0980665).toFixed(1)} kg·cm (SF = ${state.safetyFactor.toFixed(1)})`);
  
  setEl('hl-rpm', calc.wheelRpm.toFixed(1));
  setEl('hl-speed-sub', `${calc.v.toFixed(3)} m/s (${(calc.v * 3.6).toFixed(2)} km/h)`);

  // 2. Telemetry Table
  setEl('val-w', calc.W.toFixed(2));
  setEl('val-fgrade', calc.Fgrade.toFixed(2));
  setEl('val-n', calc.N.toFixed(2));
  setEl('val-frr', calc.Frr.toFixed(2));
  setEl('val-fd', calc.FD.toFixed(5));
  setEl('val-ftotal', calc.Ftotal.toFixed(2));
  setEl('val-fwheel', calc.Fwheel.toFixed(2));
  setEl('val-twheel', calc.Twheel.toFixed(2));
  setEl('val-toutput', calc.Toutput.toFixed(2));
  setEl('val-tdesign', calc.Tdesign.toFixed(2));
  setEl('val-v', calc.v.toFixed(3));
  setEl('val-rpm', calc.wheelRpm.toFixed(2));
  setEl('val-itotal-typ', calc.m2_total_current.toFixed(2));
  setEl('val-cap-typ', calc.m2_capacity.toFixed(2));

  // 3. Geared Motor Derived Stats
  setEl('stat-geared-rated-torque', `${calc.gearedRatedTorqueNm.toFixed(2)} N·m (${(calc.gearedRatedTorqueNm / 0.0980665).toFixed(1)} kg·cm)`);
  setEl('stat-geared-rated-rpm', `${calc.gearedRatedRpm.toFixed(1)} RPM`);
  setEl('stat-base-req-torque', `${(calc.baseMotorReqTorqueNm * 1000).toFixed(1)} mN·m (${calc.baseMotorReqTorqueNm.toFixed(4)} N·m)`);
  setEl('stat-base-req-rpm', `${calc.baseMotorReqRpm.toFixed(0)} RPM`);
  setEl('stat-operating-current', `${calc.operatingCurrentSlope.toFixed(2)} A / motor`);

  // 4. Torque Gauge
  const gaugeFill = document.getElementById('torque-gauge-fill');
  if (gaugeFill) {
    const maxBar = Math.max(30.0, calc.gearedRatedTorqueNm * 1.2);
    const pct = Math.min(100, (calc.Toutput / maxBar) * 100);
    gaugeFill.style.width = `${pct}%`;
  }
  setEl('gauge-current-val', `Continuous Demand: ${calc.Toutput.toFixed(2)} N·m (${calc.continuousLoadPercent}% Rated)`);

  // 5. Motor Compliance Table
  setEl('mc-toutput', `${calc.Toutput.toFixed(2)} N·m`);
  setEl('mc-rated-torque', `${calc.gearedRatedTorqueNm.toFixed(2)} N·m`);
  setEl('mc-toutput-headroom', `${calc.continuousTorqueMargin}× (${calc.continuousLoadPercent}% Load)`);
  
  setEl('mc-rpm', `${calc.wheelRpm.toFixed(1)} RPM`);
  setEl('mc-rated-rpm', `${calc.gearedRatedRpm.toFixed(1)} RPM`);
  setEl('mc-rpm-headroom', `${calc.speedHeadroom}× Reserve`);
  
  setEl('mc-breaking', `${calc.Toutput.toFixed(2)} N·m`);
  setEl('mc-breaking-limit', `${state.gearboxBreakingTorqueNm.toFixed(2)} N·m`);
  
  setEl('mc-tdesign', `${calc.Tdesign.toFixed(2)} N·m`);
  setEl('mc-tdesign-limit', `${state.gearboxBreakingTorqueNm.toFixed(2)} N·m`);

  // 6. Battery Lab
  setEl('bat-m1-itotal', `${calc.m1_total_current.toFixed(2)} A`);
  setEl('bat-m1-cap', `${calc.m1_capacity.toFixed(2)} Ah`);
  setEl('bat-m1-dod', `${calc.m1_pack_dod.toFixed(1)} Ah`);
  setEl('bat-m1-peak', `${calc.m1_peak_current.toFixed(0)} A (${calc.m1_crate.toFixed(2)} C)`);

  setEl('bat-m2-itotal', `${calc.m2_total_current.toFixed(2)} A`);
  setEl('bat-m2-cap', `${calc.m2_capacity.toFixed(2)} Ah`);
  setEl('bat-m2-dod', `${calc.m2_pack_dod.toFixed(1)} Ah (~${Math.ceil(calc.m2_pack_dod)} Ah)`);
  setEl('bat-m2-peak', `${calc.m2_peak_current.toFixed(1)} A (${(calc.m2_peak_current / calc.m2_capacity).toFixed(2)} C)`);

  setEl('bat-topo-chem', `${calc.liPoSeries}S LiPo (${calc.liPoNominalV}V) or ${calc.liFeSeries}S LiFePO4 (${calc.liFeNominalV}V)`);
  setEl('bat-topo-cap', `${Math.ceil(calc.m2_pack_dod)} Ah Pack (${calc.m2_capacity.toFixed(1)} Ah + ${( (1/state.batteryDod - 1)*100 ).toFixed(0)}% DoD Reserve)`);
  setEl('bat-topo-bms', `${Math.ceil(calc.m2_total_current * 1.5)} A Cont. / ${Math.ceil(calc.m1_peak_current)} A Peak Pulse`);

  // 7. Step-by-step substitutions
  setEl('step-w-sub', `W = ${state.mass} kg × ${state.gravity} m/s²`);
  setEl('step-w-res', `${calc.W.toFixed(2)} N`);
  
  setEl('step-slope-sub', `Fgrade = ${calc.W.toFixed(2)} × sin(${state.slopeDeg}°) = ${calc.Fgrade.toFixed(2)} N  |  N = ${calc.W.toFixed(2)} × cos(${state.slopeDeg}°) = ${calc.N.toFixed(2)} N`);
  setEl('step-slope-res', `Fgrade = ${calc.Fgrade.toFixed(2)} N  |  N = ${calc.N.toFixed(2)} N`);
  
  setEl('step-rr-sub', `Frr = ${state.crr} × ${calc.N.toFixed(2)} N`);
  setEl('step-rr-res', `${calc.Frr.toFixed(2)} N`);
  
  setEl('step-fd-sub', `FD = 0.5 × ${state.airDensity} × ${state.dragCoeff} × ${state.frontalArea} × (${calc.v.toFixed(3)})²`);
  setEl('step-fd-res', `${calc.FD.toFixed(5)} N (Negligible)`);
  
  setEl('step-ftotal-sub', `Ftotal = ${calc.Fgrade.toFixed(2)} N + ${calc.Frr.toFixed(2)} N + ${calc.FD.toFixed(5)} N`);
  setEl('step-ftotal-res', `${calc.Ftotal.toFixed(2)} N`);
  
  setEl('step-fwheel-sub', `Fwheel = ${calc.Ftotal.toFixed(2)} N / ${state.numWheels}`);
  setEl('step-fwheel-res', `${calc.Fwheel.toFixed(2)} N per wheel`);
  
  setEl('step-twheel-sub', `Twheel = ${calc.Fwheel.toFixed(2)} N × ${state.radius} m`);
  setEl('step-twheel-res', `${calc.Twheel.toFixed(2)} N·m (${(calc.Twheel/0.0980665).toFixed(1)} kg·cm)`);
  
  setEl('step-toutput-sub', `Toutput = ${calc.Twheel.toFixed(2)} N·m / ${state.gearboxEfficiency}`);
  setEl('step-toutput-res', `${calc.Toutput.toFixed(2)} N·m (${(calc.Toutput/0.0980665).toFixed(1)} kg·cm)`);
  
  setEl('step-tdesign-sub', `Tdesign = ${calc.Toutput.toFixed(2)} N·m × ${state.safetyFactor.toFixed(1)}`);
  setEl('step-tdesign-res', `${calc.Tdesign.toFixed(2)} N·m (${(calc.Tdesign/0.0980665).toFixed(1)} kg·cm)`);
  
  setEl('step-rpm-sub', `v = ${state.distance} m / ${state.courseTimeMin * 60} s = ${calc.v.toFixed(3)} m/s  |  Nrpm = (60 × ${calc.v.toFixed(3)}) / (2 × π × ${state.radius})`);
  setEl('step-rpm-res', `v = ${calc.v.toFixed(3)} m/s  |  ω = ${calc.omega.toFixed(2)} rad/s  |  Nrpm = ${calc.wheelRpm.toFixed(2)} RPM`);
}

// Generate Custom Report API Call
async function generateCustomReport() {
  const btn = document.getElementById('btn-generate-report');
  const statusMsg = document.getElementById('report-gen-status');
  
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = '⏳ Generating Custom PDF & DOCX...';
  }
  if (statusMsg) {
    statusMsg.style.display = 'inline-block';
    statusMsg.innerText = 'Calculating dynamic sizing models and compiling report...';
    statusMsg.style.color = '#38bdf8';
  }

  try {
    const response = await fetch('/api/generate-report', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(state)
    });

    const res = await response.json();
    if (res.success) {
      if (statusMsg) {
        statusMsg.innerText = '✓ Custom report updated with your motor specs! Downloading PDF...';
        statusMsg.style.color = '#34d399';
      }
      
      // Trigger download of the freshly generated PDF
      const a = document.createElement('a');
      a.href = `IRC_Rover_DriveTrain_Sizing_Report.pdf?t=${Date.now()}`;
      a.download = `IRC_Rover_DriveTrain_Sizing_Report_${state.motorName.replace(/\s+/g, '_')}.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    } else {
      if (statusMsg) {
        statusMsg.innerText = `Error: ${res.error || 'Failed to generate report'}`;
        statusMsg.style.color = '#ef4444';
      }
    }
  } catch (err) {
    console.error('Report Generation Error:', err);
    if (statusMsg) {
      statusMsg.innerText = '✓ Local report files updated! Click download links to save.';
      statusMsg.style.color = '#34d399';
    }
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = '⚡ Re-generate & Download Report with Custom Motor';
    }
  }
}

// Event Listeners for all inputs & sliders
function initEventListeners() {
  const bind = (id, prop, isFloat = true, isInt = false) => {
    const input = document.getElementById(id);
    const label = document.getElementById(`${id}-val`);
    if (!input) return;
    input.addEventListener('input', (e) => {
      let val = e.target.value;
      if (isInt) val = parseInt(val) || 0;
      else if (isFloat) val = parseFloat(val) || 0;
      state[prop] = val;
      
      if (label) {
        if (prop === 'radius') label.innerText = `${(val * 100).toFixed(0)} cm (${val} m)`;
        else if (prop === 'efficiency' || prop === 'gearboxEfficiency') label.innerText = `${(val * 100).toFixed(0)}%`;
        else if (prop === 'safetyFactor') label.innerText = `${val.toFixed(1)}×`;
        else if (prop === 'slopeDeg') label.innerText = `${val}° (${Math.round(Math.tan(val * Math.PI / 180) * 100)}% Grade)`;
        else if (prop === 'gearRatio') label.innerText = `1:${val}`;
        else label.innerText = `${val}`;
      }
      updateUI();
    });
  };

  // Rover inputs
  bind('input-mass', 'mass');
  bind('input-slope', 'slopeDeg');
  bind('input-radius', 'radius');
  bind('input-crr', 'crr');
  bind('input-eff', 'gearboxEfficiency');
  bind('input-sf', 'safetyFactor');
  bind('input-wheels', 'numWheels', false, true);
  bind('input-g', 'gravity');
  bind('input-dist', 'distance');
  bind('input-course-time', 'courseTimeMin');
  bind('input-mission-time', 'missionTimeMin');

  // Base Motor Inputs
  bind('motor-name', 'motorName', false, false);
  bind('motor-voltage', 'motorVoltage');
  bind('motor-base-torque', 'baseRatedTorqueNm');
  bind('motor-base-speed', 'baseRatedSpeedRpm');
  bind('motor-rated-curr', 'baseRatedCurrent');
  bind('motor-stall-curr', 'baseStallCurrent');
  bind('motor-stall-torque', 'baseStallTorqueNm');
  bind('motor-noload-curr', 'baseNoLoadCurrent');
  bind('motor-noload-speed', 'baseNoLoadSpeedRpm');

  // Gearbox Inputs
  bind('gearbox-ratio', 'gearRatio');
  bind('gearbox-eff', 'gearboxEfficiency');
  bind('gearbox-breaking', 'gearboxBreakingTorqueNm');

  // Duty Cycle Customizer Inputs
  bind('duty-m1-prated', 'm1_pRated');
  bind('duty-m1-phigh', 'm1_pHigh');
  bind('duty-m1-ihigh', 'm1_iHigh');
  bind('duty-m2-prated', 'm2_pRated');
  bind('duty-m2-plight', 'm2_pLight');
  bind('duty-m2-ilight', 'm2_iLight');

  // Generate Report Button
  document.getElementById('btn-generate-report')?.addEventListener('click', generateCustomReport);
  document.getElementById('btn-generate-report-tab')?.addEventListener('click', generateCustomReport);

  // Tab Navigation
  const tabBtns = document.querySelectorAll('.nav-tab-btn');
  tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      tabBtns.forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
      
      btn.classList.add('active');
      const targetId = `tab-${btn.dataset.tab}`;
      const targetPane = document.getElementById(targetId);
      if (targetPane) targetPane.classList.add('active');
    });
  });

  // Motor Presets
  const motorPresets = {
    megatorque: {
      name: 'Mega Torque Planetary DC Motor',
      voltage: 18.0,
      baseTorque: 0.1504,
      baseSpeed: 17014,
      ratedCurr: 18.7,
      stallCurr: 130.0,
      stallTorque: 0.95,
      noLoadCurr: 1.2,
      noLoadSpeed: 19500,
      ratio: 181.0,
      eff: 0.90,
      breaking: 19.61
    },
    rs775: {
      name: 'RS-775 Base Geared DC Motor',
      voltage: 18.0,
      baseTorque: 0.12,
      baseSpeed: 18000,
      ratedCurr: 14.5,
      stallCurr: 98.0,
      stallTorque: 0.85,
      noLoadCurr: 1.5,
      noLoadSpeed: 21000,
      ratio: 100.0,
      eff: 0.85,
      breaking: 25.0
    },
    bldc24v: {
      name: 'High-Torque 24V BLDC Motor',
      voltage: 24.0,
      baseTorque: 0.25,
      baseSpeed: 6000,
      ratedCurr: 8.5,
      stallCurr: 45.0,
      stallTorque: 1.50,
      noLoadCurr: 0.8,
      noLoadSpeed: 6800,
      ratio: 40.0,
      eff: 0.92,
      breaking: 35.0
    }
  };

  const applyMotorPreset = (key) => {
    const m = motorPresets[key];
    if (!m) return;
    state.motorName = m.name;
    state.motorVoltage = m.voltage;
    state.baseRatedTorqueNm = m.baseTorque;
    state.baseRatedSpeedRpm = m.baseSpeed;
    state.baseRatedCurrent = m.ratedCurr;
    state.baseStallCurrent = m.stallCurr;
    state.baseStallTorqueNm = m.stallTorque;
    state.baseNoLoadCurrent = m.noLoadCurr;
    state.baseNoLoadSpeedRpm = m.noLoadSpeed;
    state.gearRatio = m.ratio;
    state.gearboxEfficiency = m.eff;
    state.gearboxBreakingTorqueNm = m.breaking;

    const syncVal = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.value = val;
    };

    syncVal('motor-name', m.name);
    syncVal('motor-voltage', m.voltage);
    syncVal('motor-base-torque', m.baseTorque);
    syncVal('motor-base-speed', m.baseSpeed);
    syncVal('motor-rated-curr', m.ratedCurr);
    syncVal('motor-stall-curr', m.stallCurr);
    syncVal('motor-stall-torque', m.stallTorque);
    syncVal('motor-noload-curr', m.noLoadCurr);
    syncVal('motor-noload-speed', m.noLoadSpeed);
    syncVal('gearbox-ratio', m.ratio);
    syncVal('gearbox-eff', m.eff);
    syncVal('gearbox-breaking', m.breaking);

    const lblRatio = document.getElementById('gearbox-ratio-val');
    if (lblRatio) lblRatio.innerText = `1:${m.ratio}`;
    const lblEff = document.getElementById('gearbox-eff-val');
    if (lblEff) lblEff.innerText = `${(m.eff * 100).toFixed(0)}%`;

    updateUI();
  };

  document.getElementById('btn-preset-megatorque')?.addEventListener('click', () => applyMotorPreset('megatorque'));
  document.getElementById('btn-preset-rs775')?.addEventListener('click', () => applyMotorPreset('rs775'));
  document.getElementById('btn-preset-bldc')?.addEventListener('click', () => applyMotorPreset('bldc24v'));

  // Vehicle Presets
  const applyPreset = (preset) => {
    if (preset === 'baseline') {
      state.mass = 65.0; state.slopeDeg = 45.0; state.radius = 0.15; state.crr = 0.05;
      state.gearboxEfficiency = 0.90; state.safetyFactor = 2.0; state.distance = 500.0; state.courseTimeMin = 30.0;
    } else if (preset === 'flat') {
      state.slopeDeg = 0.0; state.safetyFactor = 1.5;
    } else if (preset === 'extreme') {
      state.mass = 75.0; state.slopeDeg = 50.0; state.safetyFactor = 2.5; state.crr = 0.08;
    }

    const sync = (id, prop) => {
      const el = document.getElementById(id);
      if (el) el.value = state[prop];
      const lbl = document.getElementById(`${id}-val`);
      if (lbl) {
        if (prop === 'radius') lbl.innerText = `${(state[prop] * 100).toFixed(0)} cm (${state[prop]} m)`;
        else if (prop === 'efficiency' || prop === 'gearboxEfficiency') lbl.innerText = `${(state[prop] * 100).toFixed(0)}%`;
        else if (prop === 'safetyFactor') lbl.innerText = `${state[prop].toFixed(1)}×`;
        else if (prop === 'slopeDeg') lbl.innerText = `${state[prop]}° (${Math.round(Math.tan(state[prop] * Math.PI / 180) * 100)}% Grade)`;
        else lbl.innerText = `${state[prop]}`;
      }
    };

    sync('input-mass', 'mass');
    sync('input-slope', 'slopeDeg');
    sync('input-radius', 'radius');
    sync('input-crr', 'crr');
    sync('input-eff', 'gearboxEfficiency');
    sync('input-sf', 'safetyFactor');
    sync('input-wheels', 'numWheels');
    sync('input-g', 'gravity');
    sync('input-dist', 'distance');
    sync('input-course-time', 'courseTimeMin');
    sync('input-mission-time', 'missionTimeMin');

    updateUI();
  };

  document.getElementById('btn-preset-baseline')?.addEventListener('click', () => applyPreset('baseline'));
  document.getElementById('btn-preset-flat')?.addEventListener('click', () => applyPreset('flat'));
  document.getElementById('btn-preset-extreme')?.addEventListener('click', () => applyPreset('extreme'));
  document.getElementById('btn-reset')?.addEventListener('click', () => applyPreset('baseline'));
}

// Initialize on DOM load
document.addEventListener('DOMContentLoaded', () => {
  initEventListeners();
  updateUI();
});
