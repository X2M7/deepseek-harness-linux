// Validate the exact patched dependency APIs against the installed npm tree.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const entry = process.argv[2];
const r = createRequire(entry);
const { Client } = r('@modelcontextprotocol/client');
const { StdioClientTransport } = r('@modelcontextprotocol/client/stdio');
const server = r.resolve('@modelcontextprotocol/server');
const stdio = r.resolve('@modelcontextprotocol/server/stdio');
const code = `
const { Server }=require(${JSON.stringify(server)});
const { StdioServerTransport }=require(${JSON.stringify(stdio)});
const s = new Server({name:'lite-test',version:'1.0.0'},{capabilities:{tools:{}}});
s.setRequestHandler('tools/list',()=>({tools:[{name:'echo_test',description:'Offline test',inputSchema:{type:'object',properties:{}}}]}));
s.setRequestHandler('tools/call',()=>({content:[{type:'text',text:'LITE_MCP_OK'}]}));
s.connect(new StdioServerTransport()).catch(e=>{console.error(e);process.exit(1)});
`;
const client = new Client({name:'lite-test',version:'1.0.0'}, {capabilities:{},versionNegotiation:{mode:'auto'}});
try {
    await client.connect(new StdioClientTransport({command:process.execPath,args:['-e',code]}));
    const list = await client.listTools();
    assert.equal(list.tools[0].name, 'echo_test');
    const result = await client.callTool({name:'echo_test',arguments:{}});
    assert.equal(result.content[0].text, 'LITE_MCP_OK');
} finally {
    await client.close();
}
await import(pathToFileURL(r.resolve('@deepseek-ai/dsh-mcp-client')).href);
await import(pathToFileURL(r.resolve('@deepseek-ai/dsh-cua-mcp')).href);
const work = mkdtempSync(join(tmpdir(),'lite-deps-'));
try {
    const input = join(work,'input');
    const output = join(work,'output');
    mkdirSync(input); mkdirSync(output);
    writeFileSync(join(input,'hello'),'LITE_ARCHIVE_OK');
    const tar = r('tar');
    await tar.c({file:join(work,'hello.tgz'),cwd:input,gzip:true},['hello']);
    await tar.x({file:join(work,'hello.tgz'),cwd:output});
    assert.equal(readFileSync(join(output,'hello'),'utf8'),'LITE_ARCHIVE_OK');
    for (const name of ['@deepseek-ai/libreoffice-kit','@deepseek-ai/dsh-session-log-export']) {
        const fflate = createRequire(r.resolve(name))('fflate');
        assert.equal(fflate.strFromU8(fflate.unzipSync(fflate.zipSync({hello:fflate.strToU8('LITE_ZIP_OK')})).hello),'LITE_ZIP_OK');
    }
} finally {
    rmSync(work,{recursive:true,force:true});
}
console.log('PASS: patched MCP stdio handshake and tool call; DSH imports; tar and ZIP round trips');
