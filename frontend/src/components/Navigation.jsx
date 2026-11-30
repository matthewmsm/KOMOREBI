import { NavLink } from 'react-router-dom';

export default function Navigation() {
  return (
    <nav>
      <NavLink to='/'>Сад</NavLink>{' | '}
      <NavLink to='/journal'>Журнал</NavLink>{' | '}
      <NavLink to='/dialog'>Диалог</NavLink>{' | '}
      <NavLink to='/timer'>Таймер</NavLink>{' | '}
      <NavLink to='/settings'>Настройки</NavLink>
    </nav>
  );
}