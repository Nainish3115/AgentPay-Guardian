import { ThreeElements } from '@react-three/fiber'

declare module 'react' {
  namespace JSX {
    interface IntrinsicElements extends ThreeElements {}
  }
}

// Keep the global one as fallback for older TS versions
declare global {
  namespace JSX {
    interface IntrinsicElements extends ThreeElements {}
  }
}
