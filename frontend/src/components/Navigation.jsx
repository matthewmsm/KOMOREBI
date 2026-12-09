import { NavLink } from 'react-router-dom';

const NAV_ITEMS = [
  { to: '/', label: 'Сад' },
  { to: '/journal', label: 'Журнал' },
  { to: '/dialog', label: 'Диалог' },
  { to: '/timer', label: 'Таймер' },
  { to: '/settings', label: 'Настройки' },
];

function SeedBadge({ count }) {
    return (
      <span
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 6,
          padding: '4px 10px',
          borderRadius: 999,
          background: '#f3efe6',
          border: '1px solid #d8cfc0',
          fontWeight: 600,
        }}
      >
        <img
          src="/sprites/icon_currency2.png"
          alt="семечки"
          width={18}
          height={18}
          style={{ objectFit: 'contain' }}
          onError={(e) => {
            e.currentTarget.style.display = 'none';
          }}
        />
        <span>{count ?? 0}</span>
      </span>
    );
  }

export default function Navigation({ balance }) {
  return (
    <header className="top-nav">
      <nav className="nav-links">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) =>
              isActive ? 'nav-tab nav-tab-active' : 'nav-tab'
            }
          >
            {item.label}
          </NavLink>
        ))}
      </nav>
      <div className="seed-badge">
          <SeedBadge count={balance}/>
      </div>
    </header>
  );
}
