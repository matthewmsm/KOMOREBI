import { NavLink } from 'react-router-dom';

const NAV_ITEMS = [
  { to: '/', label: 'Сад' },
  { to: '/journal', label: 'Журнал' },
  { to: '/dialog', label: 'Диалог' },
  { to: '/timer', label: 'Таймер' },
  { to: '/settings', label: 'Настройки' },
];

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
      <div className="seed-badge">Семечки: {balance}</div>
    </header>
  );
}
