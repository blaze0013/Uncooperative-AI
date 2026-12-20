import Editor from '@monaco-editor/react';
export default function App() { return <main><h1>The Inquisitor</h1><p>Stop getting answers. Start earning them.</p><Editor height="70vh" language="python" theme="vs-dark" defaultValue={'def total(arr):\n    s = 0\n    for i in range(len(arr) + 1):\n        s += arr[i]\n    return s\n'}/></main>; }
