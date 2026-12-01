import {useEffect} from 'react';
import {MapContainer,TileLayer,CircleMarker,Rectangle,Pane,Popup,Tooltip,Polyline,GeoJSON,useMap,ZoomControl} from 'react-leaflet';
import L from 'leaflet';
import type {GeoJsonObject} from 'geojson';
import type {Geo,Location,Result,TrafficZone} from './model';
import {colors} from './model';
import 'leaflet/dist/leaflet.css';

function Fit({points,nonce}:{points:Location[];nonce:number}) {
 const map=useMap();
 useEffect(()=>{
  const fit=()=>{
   map.invalidateSize();
   if(points.length) map.fitBounds(L.latLngBounds(points.map(p=>[p.latitude,p.longitude])),{padding:[55,55],maxZoom:13});
  };
  const observer=new ResizeObserver(fit); observer.observe(map.getContainer()); fit();
  return ()=>observer.disconnect();
 },[JSON.stringify(points.map(p=>[p.latitude,p.longitude])),nonce]);
 return null;
}
export default function StudyMap({locations,result,geo,visible,links,catchments,nonce,onSelect,pinColor,trafficZones,trafficProfile}:{locations:Location[];result:Result|null;geo:Geo|null;visible:number[];links:boolean;catchments:boolean;nonce:number;onSelect:(id:string)=>void;pinColor:(id:string)=>string;trafficZones:TrafficZone[];trafficProfile:string}) {
 const color=(id:string)=>colors[((result?.clusters.find(c=>c.members.includes(id))?.id||1)-1)%colors.length];
 const find=(id:string)=>locations.find(l=>l.location_id===id);
 return <MapContainer center={[14.6,121.025]} zoom={12} zoomControl={false}>
  <TileLayer url="/tiles/{z}/{x}/{y}.png" minNativeZoom={12} maxNativeZoom={12} maxZoom={18} bounds={[[14.35,120.7],[14.85,121.4]]} attribution='© OpenStreetMap contributors · Bundled demo basemap' errorTileUrl="/blank.svg"/>
  <ZoomControl position="topright"/>
  <Fit points={locations} nonce={nonce}/>
  {trafficZones.map(({name,city,bounds:[west,south,east,north],speed_factors})=>
   <Rectangle key={city+name} bounds={[[south,west],[north,east]]}
    pathOptions={{color:'#b85d23',weight:2,dashArray:'4 4',fillOpacity:.20}}>
    <Tooltip>{city} · {name} · {trafficProfile==='baseline'?'Baseline speeds, no zone adjustment':Math.round((1-speed_factors[trafficProfile])*100)+'% modeled arterial speed reduction'}</Tooltip>
   </Rectangle>)}
  {catchments&&geo?.features.filter(f=>visible.includes(f.properties.threshold_minutes)).map((f,i)=><GeoJSON key={JSON.stringify(f)+i} data={f as GeoJsonObject} style={{color:'#278d76',weight:1.5,fillColor:'#2a9a80',fillOpacity:.08}}><Tooltip>{f.properties.location_id} · {f.properties.threshold_minutes} min · {f.properties.mode} · {f.properties.direction} location</Tooltip></GeoJSON>)}
  {links&&result?.links.map(link=>{const a=find(link.a),b=find(link.b);return a&&b?<Polyline key={link.a+link.b} positions={[[a.latitude,a.longitude],[b.latitude,b.longitude]]} pathOptions={{color:color(a.location_id),weight:2.5,dashArray:'6 7',opacity:.8}}><Tooltip>{link.a} ↔ {link.b}: {link.outbound}/{link.inbound} min</Tooltip></Polyline>:null;})}
  <Pane name="locations" style={{zIndex:450}}>{locations.map(l=><CircleMarker key={l.location_id} center={[l.latitude,l.longitude]} radius={10} pathOptions={{color:'white',weight:3,fillColor:pinColor(l.location_id),fillOpacity:1}}>
   <Tooltip permanent={locations.length<=12} direction="right" offset={[12,0]} className="pointlabel">{l.name||l.location_id}</Tooltip>
   <Popup><strong>{l.name||l.location_id}</strong><br/>{l.location_id} · {l.firm||'No group'}<br/>{l.latitude}, {l.longitude}<br/>Cluster {result?.clusters.find(c=>c.members.includes(l.location_id))?.id||'—'}<br/><button onClick={()=>onSelect(l.location_id)}>Select for catchment</button></Popup>
  </CircleMarker>)}</Pane>
 </MapContainer>;
}
