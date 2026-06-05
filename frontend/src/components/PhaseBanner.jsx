import { phaseLabel, isNight } from '../constants.js';

export default function PhaseBanner({ phase, day }) {
  const { kana, main, sub } = phaseLabel(phase, day);
  const night = isNight(phase);

  return (
    <header className={`phase-banner ${night ? 'is-night' : 'is-day'}`}>
      <div className="phase-banner__celestial" aria-hidden="true">
        <span className="phase-banner__orb" />
      </div>

      <div className="phase-banner__kana" aria-hidden="true">{kana}</div>

      <div className="phase-banner__text">
        <div className="phase-banner__eyebrow">
          {night ? '夜幕降臨' : '晝光當空'}
        </div>
        <h1 className="phase-banner__main">{main}</h1>
        {sub && <p className="phase-banner__sub">{sub}</p>}
      </div>
    </header>
  );
}
