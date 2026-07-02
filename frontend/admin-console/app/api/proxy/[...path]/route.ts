import { NextRequest, NextResponse } from 'next/server';

export async function GET(request: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
    const { path } = await params;
    return handleRequest(request, path);
}

export async function POST(request: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
    const { path } = await params;
    return handleRequest(request, path);
}

export async function PUT(request: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
    const { path } = await params;
    return handleRequest(request, path);
}

export async function DELETE(request: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
    const { path } = await params;
    return handleRequest(request, path);
}

export async function PATCH(request: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
    const { path } = await params;
    return handleRequest(request, path);
}

async function handleRequest(request: NextRequest, pathSegments: string[]) {
  const path = pathSegments.join('/');
  const backendUrl = (process.env.NEXT_PUBLIC_BFF_URL || 'http://127.0.0.1:8003').replace(/\/$/, '');
  try {
    
    const url = new URL(request.url);
    const targetUrl = `${backendUrl}/${path}${url.search}`;
    
    console.log(`[Next.js Proxy] ${request.method} -> ${targetUrl}`);
    
    const headers = new Headers(request.headers);
    headers.delete('host');
    headers.set('Connection', 'close'); // Force close to avoid socket issues
    
    let body: any = null;
    const hasBody = request.method !== 'GET' && request.method !== 'HEAD';
    
    if (hasBody) {
        try {
            body = await request.blob();
        } catch (e) {
            console.warn(`[Next.js Proxy] Could not read body for ${request.method} ${path}:`, e);
        }
    }

    const fetchOptions: RequestInit = {
      method: request.method,
      headers: headers,
      body: body,
      cache: 'no-store'
    };

    // NFR-MAINT-005: Only use duplex: 'half' if body is present to avoid Node.js fetch TypeErrors
    if (body) {
        // @ts-ignore
        fetchOptions.duplex = 'half';
    }

    const response = await fetch(targetUrl, fetchOptions);

    // Special handling for streaming (RAG/System Status)
    const contentType = response.headers.get('content-type') || '';
    if (contentType.includes('text/event-stream')) {
        return new NextResponse(response.body, {
            status: response.status,
            statusText: response.statusText,
            headers: {
                'Content-Type': 'text/event-stream',
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
            },
        });
    }

    // Stream the response body instead of buffering into ArrayBuffer to avoid heap OOM.
    // Clone headers to avoid read-only issues.
    const newHeaders = new Headers(response.headers);
    newHeaders.delete('content-encoding');
    newHeaders.delete('content-length'); // Length may be wrong after removing encoding

    return new NextResponse(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers: newHeaders
    });
  } catch (error) {
    const errorMsg = error instanceof Error ? error.message : String(error);
    const errorStack = error instanceof Error ? error.stack : '';
    console.error(`[Next.js Proxy] CRITICAL ERROR proxying to /${path}:`, error);
    
    // Write to a temporary file for the agent to see
    try {
        const fs = require('fs');
        const logMsg = `[${new Date().toISOString()}] Proxy Error to ${path}\nTarget: ${backendUrl}/${path}\nError: ${errorMsg}\nStack: ${errorStack}\n\n`;
        fs.appendFileSync('c:/tmp/proxy_debug.log', logMsg);
    } catch (e) {}

    return NextResponse.json(
      { 
        error: 'Proxy Error', 
        message: errorMsg,
        path: path
      },
      { status: 502 } // Bad Gateway
    );
  }
}
