/**
 * NFR-USABILITY-005: Actionable Error Messages
 * Centralized error handling with user-friendly, actionable messages
 */

export interface ErrorDetails {
  message: string;
  action: string;
  retry?: boolean;
  link?: string;
  linkText?: string;
  code?: string;
}

export class AppError extends Error {
  code: string;
  statusCode?: number;
  
  constructor(message: string, code: string, statusCode?: number) {
    super(message);
    this.code = code;
    this.statusCode = statusCode;
    this.name = 'AppError';
  }
}

/**
 * Get actionable error message for user display
 */
export function getActionableError(error: any): ErrorDetails {
  // Network errors
  if (error.message?.includes('fetch') || error.message?.includes('NetworkError')) {
    return {
      message: 'Unable to connect to server',
      action: 'Please check your internet connection and try again.',
      retry: true,
      code: 'NETWORK_ERROR'
    };
  }
  
  // Authentication errors
  if (error.statusCode === 401 || error.code === 'AUTH_FAILED') {
    return {
      message: 'Authentication failed',
      action: 'Please check your email and password, or log in again.',
      link: '/login',
      linkText: 'Go to Login',
      code: 'AUTH_FAILED'
    };
  }
  
  // Authorization errors
  if (error.statusCode === 403) {
    return {
      message: 'Access denied',
      action: 'You don\'t have permission to perform this action. Contact your administrator if you believe this is an error.',
      code: 'FORBIDDEN'
    };
  }
  
  // Not found errors
  if (error.statusCode === 404) {
    return {
      message: 'Resource not found',
      action: 'The requested item may have been deleted or moved. Try refreshing the page.',
      retry: true,
      code: 'NOT_FOUND'
    };
  }
  
  // Validation errors
  if (error.statusCode === 422 || error.code === 'VALIDATION_ERROR') {
    return {
      message: 'Invalid input',
      action: error.message || 'Please check your input and try again.',
      code: 'VALIDATION_ERROR'
    };
  }
  
  // Rate limiting
  if (error.statusCode === 429) {
    return {
      message: 'Too many requests',
      action: 'Please wait a moment before trying again.',
      retry: true,
      code: 'RATE_LIMIT'
    };
  }
  
  // Server errors
  if (error.statusCode && error.statusCode >= 500) {
    return {
      message: 'Server error',
      action: 'Our servers are experiencing issues. Please try again in a few minutes.',
      retry: true,
      link: '/support',
      linkText: 'Contact Support',
      code: 'SERVER_ERROR'
    };
  }
  
  // Bot creation specific
  if (error.message?.includes('bot') && error.message?.includes('backend')) {
    return {
      message: 'Unable to create assistant',
      action: 'Make sure the backend service is running. Try refreshing the page.',
      retry: true,
      code: 'BOT_CREATE_FAILED'
    };
  }
  
  // File upload errors
  if (error.code === 'FILE_TOO_LARGE') {
    return {
      message: 'File is too large',
      action: 'Please select a file smaller than 10MB.',
      code: 'FILE_TOO_LARGE'
    };
  }
  
  if (error.code === 'INVALID_FILE_TYPE') {
    return {
      message: 'Invalid file type',
      action: 'Please upload a PDF, TXT, or DOCX file.',
      code: 'INVALID_FILE_TYPE'
    };
  }
  
  // Generic fallback
  return {
    message: 'An unexpected error occurred',
    action: 'Please try again. If the problem persists, contact support.',
    retry: true,
    code: error.code || 'UNKNOWN_ERROR'
  };
}

/**
 * Format error for logging/debugging
 */
export function formatErrorForLogging(error: any): string {
  return `[${error.code || 'ERROR'}] ${error.message} (Status: ${error.statusCode || 'N/A'})`;
}
