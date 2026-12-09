// Local forwarding proxy: Chromium's CONNECT carries no Proxy-Authorization
// up front and this egress proxy drops unauthenticated CONNECTs instead of
// answering 407 (hence ERR_TUNNEL_CONNECTION_FAILED). This forwarder adds the
// VM's own egress-proxy credentials to the CONNECT and relays the tunnel.
// All traffic still goes through the single sanctioned egress proxy — this is
// plumbing, not rotation or evasion. No site block is bypassed by it.
import http from "node:http";
import net from "node:net";

const upstream = new URL(process.env.HTTPS_PROXY);
const auth = "Basic " + Buffer.from(`${decodeURIComponent(upstream.username)}:${decodeURIComponent(upstream.password)}`).toString("base64");
const UPSTREAM_HOST = upstream.hostname;
const UPSTREAM_PORT = Number(upstream.port) || 3128;

const server = http.createServer();
server.on("connect", (req, clientSocket, head) => {
  const upstreamSocket = net.connect(UPSTREAM_PORT, UPSTREAM_HOST, () => {
    upstreamSocket.write(
      `CONNECT ${req.url} HTTP/1.1\r\nHost: ${req.url}\r\nProxy-Authorization: ${auth}\r\nProxy-Connection: keep-alive\r\n\r\n`
    );
  });
  let header = Buffer.alloc(0);
  const onUpstreamData = (chunk) => {
    header = Buffer.concat([header, chunk]);
    const end = header.indexOf("\r\n\r\n");
    if (end === -1) return;
    const headLine = header.subarray(0, end).toString();
    const status = Number((headLine.match(/HTTP\/\d\.\d (\d{3})/) || [])[1]);
    if (status !== 200) {
      console.error("upstream CONNECT refused:", headLine.split("\r\n")[0], "for", req.url);
      clientSocket.write("HTTP/1.1 502 Bad Gateway\r\n\r\n");
      clientSocket.end();
      upstreamSocket.end();
      return;
    }
    // Tunnel established: switch to pure piping (remove this handler first
    // so bytes are not written twice).
    upstreamSocket.removeListener("data", onUpstreamData);
    clientSocket.write("HTTP/1.1 200 Connection Established\r\n\r\n");
    const rest = header.subarray(end + 4);
    if (rest.length) clientSocket.write(rest);
    if (head && head.length) upstreamSocket.write(head);
    upstreamSocket.pipe(clientSocket);
    clientSocket.pipe(upstreamSocket);
  };
  upstreamSocket.on("data", onUpstreamData);
  upstreamSocket.on("error", () => { clientSocket.end(); });
  clientSocket.on("error", () => { upstreamSocket.end(); });
});

server.listen(18080, "127.0.0.1", () => console.log("forwarder on 127.0.0.1:18080 ->", UPSTREAM_HOST + ":" + UPSTREAM_PORT));
