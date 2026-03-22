import { NextRequest, NextResponse } from 'next/server';

const publicRoutes = ['/', '/login', '/register'];
const authOnlyRoutes = ['/select-organization']; // Requires auth but no org check
const adminRoutes = ['/admin'];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  
  // Get token from cookies or Authorization header
  const token = request.cookies.get('auth_token')?.value || 
                request.headers.get('authorization')?.replace('Bearer ', '');

  console.log(`[Middleware] ${pathname} - Token present: ${!!token}`);

  // Check if route is public
  if (publicRoutes.includes(pathname)) {
    // If authenticated, redirect from login/register to dashboard
    if (pathname !== '/' && token) {
      console.log(`[Middleware] Redirecting authenticated user from ${pathname} to dashboard`);
      return NextResponse.redirect(new URL('/dashboard', request.url));
    }
    return NextResponse.next();
  }

  // Check if route requires auth only (no org check)
  if (authOnlyRoutes.includes(pathname)) {
    if (!token) {
      console.log(`[Middleware] No token for ${pathname}, redirecting to login`);
      return NextResponse.redirect(new URL('/login', request.url));
    }
    return NextResponse.next();
  }

  // Check if user is authenticated for protected routes
  if (!token) {
    console.log(`[Middleware] No token for protected route ${pathname}, redirecting to login`);
    return NextResponse.redirect(new URL('/login', request.url));
  }

  // Check admin routes (basic check - in production, verify role from token)
  if (adminRoutes.some(route => pathname.startsWith(route))) {
    // Would need to verify user role from JWT token here
    // For now, just check if token exists
  }

  console.log(`[Middleware] Allowing access to ${pathname}`);
  return NextResponse.next();
}

export const config = {
  matcher: [
    // '/((?!api|_next/static|_next/image|favicon.ico|public).*)',
    '/((?!_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)',
  ],
};


