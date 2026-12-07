import {useEffect,useMemo,useState} from 'react';
import {CircleMarker,GeoJSON,ImageOverlay,Pane,TileLayer,Tooltip,useMap,useMapEvents} from 'react-leaflet';
import L from 'leaflet';
import type {FeatureCollection} from 'geojson';

const MANILA = L.latLngBounds([14.35,120.7],[14.85,121.4]);
const DETAILS = [
 {name:'Cebu',url:'/basemap/cebu.svg',bounds:L.latLngBounds([9.83,123.55],[10.87,124.18])},
 {name:'Davao',url:'/basemap/davao.svg',bounds:L.latLngBounds([6.72,125.18],[7.52,125.87])},
];

type CountryMap = {
 shapes:FeatureCollection;
 labels:{name:string; lat:number; lon:number; zoom:number}[];
};

const nationalStyle: L.StyleFunction = feature=>{
 switch(feature?.properties.kind){
  case 'water':return {stroke:false,fillColor:'#d7e8ed',fillOpacity:1};
  case 'land':return {color:'#aabebe',weight:0.6,fillColor:'#f1f1e7',fillOpacity:1};
  default:return {color:'#ba956b',weight:1,opacity:.75};
 }
};

export default function Basemap(){
 const map=useMap();
 const [country,setCountry]=useState<CountryMap|null>(null);
 const readView=()=>({zoom:map.getZoom(),bounds:map.getBounds()});
 const [view,setView]=useState(readView);
 useMapEvents({moveend:()=>setView(readView())});
 const renderer=useMemo(()=>L.canvas({pane:'nationalBasemap'}),[]);
 useEffect(()=>{
  const controller=new AbortController();
  fetch('/basemap/philippines.json',{signal:controller.signal})
   .then(response=>response.ok?response.json():null)
   .then(setCountry)
   .catch(()=>{});
  return ()=>controller.abort();
 },[]);

 const showDetail=view.zoom>=10;
 const labels=country?.labels.filter(place=>{
  const point=L.latLng(place.lat,place.lon);
  if(view.zoom<place.zoom||!view.bounds.contains(point))return false;
  return !showDetail||![MANILA,...DETAILS.map(area=>area.bounds)].some(bounds=>bounds.contains(point));
 });
 return <>
  <Pane name="nationalBasemap" style={{zIndex:190,pointerEvents:'none'}}>
   {country&&<GeoJSON data={country.shapes} {...{renderer,interactive:false}} style={nationalStyle}/>}
  </Pane>
  <TileLayer url="/tiles/{z}/{x}/{y}.png" minZoom={10} minNativeZoom={12} maxNativeZoom={12}
   maxZoom={18} bounds={MANILA} noWrap errorTileUrl="/blank.svg"
   attribution='© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors · Natural Earth'/>
  {showDetail&&DETAILS.filter(area=>view.bounds.intersects(area.bounds)).map(area=>
   <ImageOverlay key={area.name} bounds={area.bounds} url={area.url} pane="tilePane"
    alt={`${area.name} offline street basemap`} interactive={false}/>)}
  <Pane name="basemapLabels" style={{zIndex:340,pointerEvents:'none'}}>
   {labels?.map(place=><CircleMarker key={`${place.lat},${place.lon}`} center={[place.lat,place.lon]}
    radius={2} interactive={false} pathOptions={{color:'#607471',weight:1,fillOpacity:1}}>
    <Tooltip permanent direction="right" pane="basemapLabels" className="basemap-place">{place.name}</Tooltip>
   </CircleMarker>)}
  </Pane>
 </>;
}
