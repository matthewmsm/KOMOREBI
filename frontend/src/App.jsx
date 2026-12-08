import Garden from './pages/Garden';
import { useEffect, useState } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Navigation from './components/Navigation';
import Journal from './pages/Journal';
import Dialog from './pages/Dialog';
import Timer from './pages/Timer';
import Settings from './pages/Settings';
import { getWallet } from './api/wallet';

export default function App() {
  const [balance, setBalance] = useState(0);

  // При запуске приложения узнаём, сколько у пользователя семечек
  useEffect(() => {
    getWallet().then((wallet) => setBalance(wallet.balance));
  }, []);

  return (
    <BrowserRouter>
      <Navigation balance={balance} />
      <Routes>
        <Route path='/' element={<Garden balance={balance} setBalance={setBalance} />} />
        <Route path='/journal' element={<Journal setBalance={setBalance} />} />
        <Route path='/dialog' element={<Dialog />} />
        <Route path='/timer' element={<Timer />} />
        <Route path='/settings' element={<Settings />} />
</Routes>
    </BrowserRouter>
  );
}
