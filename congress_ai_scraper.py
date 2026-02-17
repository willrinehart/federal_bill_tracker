#!/usr/bin/env python3
"""
Congress.gov API Bill Scraper for Artificial Intelligence Bills
This script searches for bills related to artificial intelligence using the Congress.gov API
and exports the results to a CSV file.
"""

import requests
import csv
import json
import time
from datetime import datetime
from typing import List, Dict, Optional
import os
from dotenv import load_dotenv

class CongressAPIClient:
    """Client for interacting with the Congress.gov API"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.congress.gov/v3"
        self.session = requests.Session()
        self.session.headers.update({
            'X-API-Key': api_key,
            'Accept': 'application/json'
        })
        
    def search_bills(self, search_terms: List[str], congress: Optional[int] = None, 
                    limit: int = 250, offset: int = 0) -> Dict:
        """
        Search for bills using the Congress.gov API
        
        Args:
            search_terms: List of terms to search for in bill text/title
            congress: Specific congress number to search (e.g., 118 for current)
            limit: Number of results per page (max 250)
            offset: Pagination offset
            
        Returns:
            Dictionary containing API response
        """
        # Construct the search query
        query = " OR ".join([f'"{term}"' for term in search_terms])
        
        # Build URL
        if congress:
            url = f"{self.base_url}/bill/{congress}"
        else:
            url = f"{self.base_url}/bill"
            
        params = {
            'format': 'json',
            'limit': limit,
            'offset': offset
        }
        
        # Add search query if provided
        if search_terms:
            params['q'] = query
            
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            print(f"Error making API request: {e}")
            return {}
    
    def get_bill_details(self, congress: int, bill_type: str, bill_number: int) -> Dict:
        """
        Get detailed information about a specific bill
        
        Args:
            congress: Congress number
            bill_type: Type of bill (hr, s, hjres, sjres, hconres, sconres, hres, sres)
            bill_number: Bill number
            
        Returns:
            Dictionary containing detailed bill information
        """
        url = f"{self.base_url}/bill/{congress}/{bill_type}/{bill_number}"
        params = {'format': 'json'}
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            print(f"Error getting bill details: {e}")
            return {}

def extract_bill_info(bill_data: Dict) -> Dict:
    """Extract relevant information from bill data"""
    try:
        bill = bill_data
        
        # Extract basic info
        info = {
            'congress': bill.get('congress', ''),
            'bill_type': bill.get('type', ''),
            'bill_number': bill.get('number', ''),
            'title': bill.get('title', ''),
            'introduced_date': bill.get('introducedDate', ''),
            'latest_action_date': '',
            'latest_action_text': '',
            'sponsor_name': '',
            'sponsor_party': '',
            'sponsor_state': '',
            'url': bill.get('url', ''),
            'policy_area': '',
            'subjects': '',
            'summary': ''
        }
        
        # Extract latest action
        if 'latestAction' in bill and bill['latestAction']:
            latest_action = bill['latestAction']
            info['latest_action_date'] = latest_action.get('actionDate', '')
            info['latest_action_text'] = latest_action.get('text', '')
        
        # Extract sponsor information
        if 'sponsors' in bill and bill['sponsors'] and len(bill['sponsors']) > 0:
            sponsor = bill['sponsors'][0]  # Primary sponsor
            info['sponsor_name'] = sponsor.get('fullName', '')
            info['sponsor_party'] = sponsor.get('party', '')
            info['sponsor_state'] = sponsor.get('state', '')
        
        # Extract policy area and subjects
        if 'policyArea' in bill and bill['policyArea']:
            info['policy_area'] = bill['policyArea'].get('name', '')
            
        if 'subjects' in bill and bill['subjects'] and 'legislativeSubjects' in bill['subjects']:
            subjects = [item.get('name', '') for item in bill['subjects']['legislativeSubjects']]
            info['subjects'] = '; '.join(subjects)
        
        # Extract summary (if available)
        if 'summaries' in bill and bill['summaries'] and len(bill['summaries']) > 0:
            summary = bill['summaries'][0]
            info['summary'] = summary.get('text', '')[:500] + '...' if len(summary.get('text', '')) > 500 else summary.get('text', '')
        
        return info
        
    except Exception as e:
        print(f"Error extracting bill info: {e}")
        return {}

def save_to_csv(bills_data: List[Dict], filename: str):
    """Save bill data to CSV file"""
    if not bills_data:
        print("No data to save.")
        return
        
    fieldnames = [
        'congress', 'bill_type', 'bill_number', 'title', 'introduced_date',
        'latest_action_date', 'latest_action_text', 'sponsor_name', 
        'sponsor_party', 'sponsor_state', 'url', 'policy_area', 
        'subjects', 'summary'
    ]
    
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(bills_data)
    
    print(f"Saved {len(bills_data)} bills to {filename}")

def search_ai_bills(congress=118, max_results=1000, output_file=None, api_key=None):
    """
    Search for AI-related bills in Congress
    
    Args:
        congress: Congress number to search (default: 118)
        max_results: Maximum number of results to retrieve (default: 1000)
        output_file: Output CSV filename (default: auto-generated with timestamp)
        api_key: API key for Congress.gov API (default: from .env file)
    """
    # Load environment variables
    load_dotenv()
    
    # Get API key
    if not api_key:
        api_key = os.getenv('CONGRESS_API_KEY')
    
    if not api_key:
        print("Error: API key not found!")
        print("Either:")
        print("1. Set CONGRESS_API_KEY in your .env file, or")
        print("2. Pass api_key parameter to the function")
        print("\nTo get an API key, visit: https://api.congress.gov/sign-up/")
        return
    
    # Set default output filename if not provided
    if not output_file:
        output_file = f'ai_bills_118th_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    
    print(f"Searching for AI-related bills in the {congress}th Congress...")
    print(f"Output file: {output_file}")
    print(f"Max results: {max_results}")
    print()
    
    # Initialize API client
    client = CongressAPIClient(api_key)
    
    # Define AI-related search terms
    ai_search_terms = [
        "artificial intelligence",
        "machine learning",
        "neural network",
        "deep learning",
        "AI ethics",
        "algorithmic bias",
        "automated decision",
        "artificial general intelligence",
        "AGI",
        "AI safety",
        "machine intelligence",
        "cognitive computing",
        "AI governance",
        "algorithmic accountability",
        "AI regulation"
    ]
    
    print(f"Search terms: {', '.join(ai_search_terms)}")
    print()
    
    all_bills = []
    offset = 0
    limit = 250  # Maximum allowed by API
    
    while len(all_bills) < max_results:
        print(f"Fetching results {offset + 1}-{offset + limit}...")
        
        # Search for bills
        response = client.search_bills(
            search_terms=ai_search_terms,
            congress=congress,
            limit=limit,
            offset=offset
        )
        
        if not response or 'bills' not in response:
            print("No more results found.")
            break
            
        bills = response['bills']
        
        if not bills:
            print("No more bills found.")
            break
        
        # Process each bill
        for bill in bills:
            if len(all_bills) >= max_results:
                break
                
            bill_info = extract_bill_info(bill)
            if bill_info:
                all_bills.append(bill_info)
                
        # Check if we have more results
        pagination = response.get('pagination', {})
        if not pagination.get('next'):
            print("Reached end of results.")
            break
            
        offset += limit
        time.sleep(0.1)  # Rate limiting courtesy
    
    print(f"Found {len(all_bills)} AI-related bills")
    
    # Save to CSV
    if all_bills:
        save_to_csv(all_bills, output_file)
        
        # Print some statistics
        print("\n=== SUMMARY ===")
        print(f"Total bills found: {len(all_bills)}")
        
        # Count by bill type
        bill_types = {}
        for bill in all_bills:
            bill_type = bill.get('bill_type', 'Unknown')
            bill_types[bill_type] = bill_types.get(bill_type, 0) + 1
        
        print("\nBills by type:")
        for bill_type, count in sorted(bill_types.items()):
            print(f"  {bill_type}: {count}")
        
        # Count by congress
        congresses = {}
        for bill in all_bills:
            congress_num = bill.get('congress', 'Unknown')
            congresses[congress_num] = congresses.get(congress_num, 0) + 1
            
        print("\nBills by Congress:")
        for congress_num, count in sorted(congresses.items(), reverse=True):
            print(f"  {congress_num}th Congress: {count}")
            
        return all_bills
    else:
        print("No AI-related bills found.")
        return []

def main():
    """Main function for command line usage"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Search for AI-related bills in the 118th Congress')
    parser.add_argument('--api-key', help='API key for Congress.gov API (optional if set in .env)')
    parser.add_argument('--congress', type=int, default=118, help='Congress number to search (default: 118)')
    parser.add_argument('--output', help='Output CSV filename (default: auto-generated with timestamp)')
    parser.add_argument('--max-results', type=int, default=1000, help='Maximum number of results to retrieve')
    
    args = parser.parse_args()
    
    # Call the search function
    search_ai_bills(
        congress=args.congress,
        max_results=args.max_results,
        output_file=args.output,
        api_key=args.api_key
    )

if __name__ == "__main__":
    main()