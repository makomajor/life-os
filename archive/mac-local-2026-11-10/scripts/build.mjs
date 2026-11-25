import {build} from 'esbuild';
await build({entryPoints:['frontend/main.tsx'],bundle:true,minify:true,format:'esm',jsx:'automatic',outfile:'static/assets/app.js',target:['safari16.4'],define:{'process.env.NODE_ENV':'"production"'}});
