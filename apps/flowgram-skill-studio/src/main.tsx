import 'reflect-metadata';
import { createRoot } from 'react-dom/client';
import '@flowgram.ai/free-layout-editor/index.css';
import './styles.css';

import { StudioApp } from './studio';

createRoot(document.getElementById('root')!).render(<StudioApp />);

