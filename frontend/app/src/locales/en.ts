import type de from './de'

export default {
  app: {
    title: 'Modular Admin',
    navigation: 'Navigation',
    toggleTheme: 'Toggle light/dark',
    language: 'Language',
    logout: 'Sign out',
    role: { admin: 'Administrator', viewer: 'Viewer' },
  },
  login: {
    title: 'Sign in',
    subtitle: 'Please sign in with your account',
    username: 'Username',
    password: 'Password',
    submit: 'Sign in',
    required: 'Required',
    invalid: 'Invalid username or password',
    rateLimited: 'Too many attempts. Please wait a minute.',
    failed: 'Sign-in failed. Is the backend reachable?',
  },
  errors: {
    notFound: 'Page not found',
    forbidden: 'You are not allowed to view this page',
    back: 'Back to start',
  },
} satisfies typeof de
