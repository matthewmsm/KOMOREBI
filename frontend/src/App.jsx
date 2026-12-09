import { useEffect, useState } from 'react';
import { BrowserRouter, Routes, Route, useLocation } from 'react-router-dom';
import Navigation from './components/Navigation';
import Garden from './pages/Garden';
import Journal from './pages/Journal';
import Dialog from './pages/Dialog';
import Timer from './pages/Timer';
import Settings from './pages/Settings';
import { getWallet } from './api/wallet';
import { checkVisit } from './api/preferences';

function AppContent({ balance, setBalance, welcomeBanner, setWelcomeBanner }) {
  const { pathname } = useLocation();
  const isGardenRoute = pathname === '/';

  return (
    <>
      <Navigation balance={balance} />

      {welcomeBanner && (
        <div
          role="status"
          style={{
            padding: '10px 14px',
            margin: '8px 0',
            borderRadius: 8,
            background: '#eef6ee',
            border: '1px solid #b7d7b8',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 12,
          }}
        >
          <span>{welcomeBanner}</span>
          <button
            type="button"
            onClick={() => setWelcomeBanner('')}
            style={{ minHeight: 36, padding: '0 10px' }}
          >
            Закрыть
          </button>
        </div>
      )}

      <div style={{ display: isGardenRoute ? 'block' : 'none' }}>
        <Garden balance={balance} setBalance={setBalance} />
      </div>

      <Routes>
        <Route path="/" element={null} />
        <Route path="/journal" element={<Journal setBalance={setBalance} />} />
        <Route path="/dialog" element={<Dialog />} />
        <Route path="/timer" element={<Timer setBalance={setBalance} />} />
        <Route path="/settings" element={<Settings />} />
      </Routes>
    </>
  );
}

export default function App() {
  const [balance, setBalance] = useState(0);
  const [welcomeBanner, setWelcomeBanner] = useState('');

  useEffect(() => {
    getWallet()
      .then((wallet) => {
        if (typeof wallet?.balance === 'number') {
          setBalance(wallet.balance);
        }
      })
      .catch(() => {});

    checkVisit()
      .then((visit) => {
        if (visit?.welcome_back) {
          setWelcomeBanner(visit.message || 'С возвращением! Выберем один спокойный шаг?');
        }
        if (typeof visit?.balance === 'number') {
          setBalance(visit.balance);
        }
      })
      .catch(() => {});
  }, []);

  return (
    <BrowserRouter>
      <AppContent
        balance={balance}
        setBalance={setBalance}
        welcomeBanner={welcomeBanner}
        setWelcomeBanner={setWelcomeBanner}
      />
    </BrowserRouter>
  );
}
