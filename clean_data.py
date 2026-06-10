import re

def clean_linkedin_data(input_file, output_file):
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Split the content by the marker "Feed post number " followed by digits
    posts_raw = re.split(r'Feed post number \d+\n?', content)
    
    if len(posts_raw) > 1:
        posts = posts_raw[1:]
    else:
        posts = []

    cleaned_posts = []
    for i, post in enumerate(posts, 1):
        post = post.replace('Skip to Groups Members Card', '').strip()
        lines = post.split('\n')
        
        main_post_lines = []
        passed_header = False  # Track if we have moved past the poster's profile info
        
        for line in lines:
            line_stripped = line.strip()
            
            if not line_stripped:
                continue
                
            # If we hit the "Send" button, stop processing (ignores comments)
            if line_stripped == 'Send':
                break
                
            # --- HEADER REMOVAL LOGIC ---
            if not passed_header:
                # The end of the user profile block usually ends with a timestamp line.
                # It looks like: "12h • 12 hours ago • Visible to anyone on or off LinkedIn"
                # Or sometimes just "10h" if it's shorter.
                
                # Check for the long timestamp
                if 'Visible to anyone' in line_stripped or 'ago •' in line_stripped:
                    passed_header = True
                    continue  # Skip the timestamp line itself
                
                # We also want to skip lines before the timestamp (like name, headline, '• 2nd')
                continue
                
            # --- MAIN POST CLEANUP LOGIC ---
            ui_elements = [
                'Like', 'Comment', 'Repost', '…more', 'Follow', 
                'timeline', 'See content credentials', 'Activate to view larger image,',
                'diagram, text', 'likesupportlove', 'likesupport', 'like', 'love', 'celebrate'
            ]
            
            # Skip number-only lines in the UI area
            if re.match(r'^\d+ (comment|comments|repost|reposts)$', line_stripped):
                continue
            if line_stripped.isdigit():
                continue
                
            if line_stripped in ui_elements:
                continue
                
            # Skip "View X graphic link" just in case it appears in the body
            if line_stripped.startswith('View ') and 'graphic link' in line_stripped:
                continue
                
            main_post_lines.append(line_stripped)
                
        # Format the output beautifully
        if main_post_lines:
            cleaned_post_text = '\n'.join(main_post_lines)
            final_text = f"================ POST {i} ================\n{cleaned_post_text}\n"
            cleaned_posts.append(final_text)

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(cleaned_posts))
    
    print(f"Successfully removed headers and extracted {len(cleaned_posts)} clean posts into {output_file}")

if __name__ == "__main__":
    clean_linkedin_data('data.md', 'cleaned_posts.md')
