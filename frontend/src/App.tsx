import { useEffect, useState } from 'react';
import { Activity, CircleCheck, CircleAlert, Network, Router, Server, Workflow } from 'lucide-react';

type Device = {
  device_id: string;
  name: string;
  device_type: 'router' | 'switch' | 'server';
  ip_address: string;
  status: 'online' | 'offline';
};

type InventoryState =
  | { status: 'loading' }
  | { status: 'ready'; devices: Device[] }
  | { status: 'error' };

function isDevice(value: unknown): value is Device {
  if (typeof value !== 'object' || value === null) return false;
  const device = value as Record<string, unknown>;
  return typeof device.device_id === 'string'
    && typeof device.name === 'string'
    && typeof device.ip_address === 'string'
    && ['router', 'switch', 'server'].includes(String(device.device_type))
    && ['online', 'offline'].includes(String(device.status));
}

const typeIcons = { router: Router, switch: Workflow, server: Server };

export function App() {
  const [inventory, setInventory] = useState<InventoryState>({ status: 'loading' });

  useEffect(() => {
    const controller = new AbortController();
    async function loadInventory() {
      try {
        const response = await fetch('/devices', { signal: controller.signal });
        if (!response.ok) throw new Error('Device request failed');
        const data: unknown = await response.json();
        if (!Array.isArray(data) || !data.every(isDevice)) {
          throw new Error('Invalid device response');
        }
        if (!controller.signal.aborted) setInventory({ status: 'ready', devices: data });
      } catch {
        if (!controller.signal.aborted) setInventory({ status: 'error' });
      }
    }
    void loadInventory();
    return () => controller.abort();
  }, []);

  const devices = inventory.status === 'ready' ? inventory.devices : [];
  const online = devices.filter((device) => device.status === 'online').length;
  const offline = devices.filter((device) => device.status === 'offline').length;
  const metrics = [
    { label: 'Total Devices', count: devices.length, Icon: Network, tone: 'total' },
    { label: 'Online Devices', count: online, Icon: CircleCheck, tone: 'online' },
    { label: 'Offline Devices', count: offline, Icon: CircleAlert, tone: 'offline' },
  ];

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="header-inner">
          <div className="brand"><Activity aria-hidden="true" /><span>NetPulse</span></div>
          <span className="header-label">Network Operations</span>
        </div>
      </header>
      <main aria-busy={inventory.status === 'loading'}>
        <div className="page-heading">
          <div><p className="eyebrow">NETWORK / INVENTORY</p><h1>Device Overview</h1></div>
          <span className="inventory-label"><Network size={16} aria-hidden="true" />Device Inventory</span>
        </div>
        <section className="metrics" aria-label="Device summary">
          {metrics.map(({ label, count, Icon, tone }) => (
            <article className={`metric ${tone}`} key={label}>
              <div className="metric-label"><h2>{label}</h2><Icon size={20} aria-hidden="true" /></div>
              <p className="metric-count">{inventory.status === 'ready' ? count : '--'}</p>
            </article>
          ))}
        </section>
        <section className="inventory" aria-labelledby="inventory-title">
          <div className="inventory-heading">
            <h2 id="inventory-title">Device Inventory</h2>
            {inventory.status === 'ready' && <span>{devices.length} devices</span>}
          </div>
          {inventory.status === 'loading' && <p className="state-message" role="status">Loading device inventory...</p>}
          {inventory.status === 'error' && (
            <p className="state-message error" role="alert">Device inventory is unavailable. Please try again later.</p>
          )}
          {inventory.status === 'ready' && devices.length === 0 && (
            <p className="state-message" role="status">No devices found.</p>
          )}
          {inventory.status === 'ready' && devices.length > 0 && (
            <div className="table-scroll" tabIndex={0} role="region" aria-label="Device inventory table">
              <table>
                <caption className="sr-only">Registered devices and their current status</caption>
                <thead><tr><th scope="col">Device ID</th><th scope="col">Name</th><th scope="col">Type</th><th scope="col">IP Address</th><th scope="col">Status</th></tr></thead>
                <tbody>
                  {devices.map((device) => {
                    const TypeIcon = typeIcons[device.device_type];
                    return (
                      <tr key={device.device_id}>
                        <th scope="row" className="device-id">{device.device_id}</th>
                        <td className="device-name">{device.name}</td>
                        <td><span className="device-type"><TypeIcon size={16} aria-hidden="true" />{device.device_type}</span></td>
                        <td className="ip-address">{device.ip_address}</td>
                        <td><span className={`status ${device.status}`}><span className="status-dot" aria-hidden="true" />{device.status}</span></td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
      <footer>NetPulse<span>Device Inventory</span></footer>
    </div>
  );
}