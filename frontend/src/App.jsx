import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Navigation from './components/Navigation';
import Journal from './pages/Journal';
import Dialog from './pages/Dialog';
import Timer from './pages/Timer';
import Settings from './pages/Settings';

export default function App() {
  return (
    <BrowserRouter>
      <Navigation />
      <Routes>
        <Route path='/' element={<h1>Сад (скоро здесь будет игра)</h1>} />
        <Route path='/journal' element={<Journal />} />
        <Route path='/dialog' element={<Dialog />} />
        <Route path='/timer' element={<Timer />} />
        <Route path='/settings' element={<Settings />} />
      </Routes>
    </BrowserRouter>
  );
}
