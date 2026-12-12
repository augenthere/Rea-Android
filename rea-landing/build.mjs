import { spawn } from 'child_process';
import { mkdirSync } from 'fs';

mkdirSync('dist', { recursive: true });

const esbuildBin = '/data/local/tmp/rea-build/esbuild/esbuild';

const args = [
  'src/main.tsx',
  '--bundle',
  '--outfile=dist/bundle.js',
  '--format=esm',
  '--target=es2020',
  '--platform=browser',
  '--jsx=automatic',
  '--jsx-import-source=react',
  '--define:process.env.NODE_ENV="production"',
  '--loader:.tsx=tsx',
  '--loader:.ts=ts',
  '--loader:.css=css'
];

console.log('Running esbuild...');
const child = spawn(esbuildBin, args, { stdio: 'inherit' });

child.on('close', (code) => {
  if (code === 0) {
    console.log('Build complete!');
  } else {
    console.error(`Build failed with code ${code}`);
    process.exit(code);
  }
});
