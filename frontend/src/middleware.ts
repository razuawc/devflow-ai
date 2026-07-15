import { NextResponse } from "next/server"
import type { NextRequest } from "next/server"

const publicPaths = [
  "/login",
  "/register",
  "/forgot-password",
  "/reset-password",
  "/verify-email",
  "/pricing",
]

const apiAuthPaths = [
  "/api/auth/login",
  "/api/auth/register",
  "/api/auth/refresh",
  "/api/auth/forgot-password",
  "/api/auth/reset-password",
]

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl
  const token = request.cookies.get("access_token")?.value
  const isPublic = publicPaths.some((p) => pathname.startsWith(p))
  const isApiAuth = apiAuthPaths.some((p) => pathname.startsWith(p))
  const isStatic = pathname.startsWith("/_next") || pathname.startsWith("/static") || pathname === "/favicon.ico"

  if (isStatic) return NextResponse.next()
  if (isApiAuth) return NextResponse.next()

  if (pathname === "/" || pathname.startsWith("/pricing")) return NextResponse.next()

  if (!token && !isPublic) {
    const loginUrl = new URL("/login", request.url)
    loginUrl.searchParams.set("redirect", pathname)
    return NextResponse.redirect(loginUrl)
  }

  return NextResponse.next()
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
}
