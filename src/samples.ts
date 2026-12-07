import {sampleLocationsCsv} from './model';
import cebuMalls from '../examples/metro-cebu-malls.csv?raw';
import davaoMalls from '../examples/davao-city-malls.csv?raw';
import condominiums from '../examples/ncr-condominiums.csv?raw';
import groceries from '../examples/ncr-supermarkets.csv?raw';
import hospitals from '../examples/ncr-hospitals.csv?raw';

export const sampleDatasets = [
 {file:'metro-manila-major-malls.csv', label:'Metro Manila malls', csv:sampleLocationsCsv},
 {file:'metro-cebu-malls.csv', label:'Metro Cebu malls', csv:cebuMalls},
 {file:'davao-city-malls.csv', label:'Davao City malls', csv:davaoMalls},
 {file:'ncr-condominiums.csv', label:'NCR condominiums', csv:condominiums},
 {file:'ncr-supermarkets.csv', label:'NCR supermarkets and hypermarkets', csv:groceries},
 {file:'ncr-hospitals.csv', label:'NCR hospitals (Levels 1–3)', csv:hospitals},
];
