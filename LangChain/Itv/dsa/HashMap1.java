import java.util.HashMap;
import java.util.Map;

public class HashMap1 {
    public boolean wordPattern(String pattern, String s) {
        // Split the input string into individual words by spaces
        String[] words = s.split(" ");
        
        // If the number of characters doesn't match the number of words, it's not a match
        if (pattern.length() != words.length) {
            return false;
        }
        
        // Use two HashMaps to track the one-to-one (bijective) mapping
        Map<Character, String> charToWord = new HashMap<>();
        Map<String, Character> wordToChar = new HashMap<>();
        
        for (int i = 0; i < pattern.length(); i++) {
            char c = pattern.charAt(i);
            String word = words[i];
            
            // Check character -> word mapping consistency
            if (charToWord.containsKey(c)) {
                if (!charToWord.get(c).equals(word)) {
                    return false;
                }
            } else {
                charToWord.put(c, word);
            }
            
            // Check word -> character mapping consistency
            if (wordToChar.containsKey(word)) {
                if (wordToChar.get(word) != c) {
                    return false;
                }
            } else {
                wordToChar.put(word, c);
            }
        }
        
        return true;
    }

    public static void main(String[] args) {
        Solution solver = new Solution();
        
        // Test Case 1: True (a -> dog, b -> cat)
        System.out.println(solver.wordPattern("abba", "dog cat cat dog")); // Output: true
        
        // Test Case 2: False (a maps to both dog and fish)
        System.out.println(solver.wordPattern("abba", "dog cat cat fish")); // Output: false
        
        // Test Case 3: False (both a and b try to map to dog)
        System.out.println(solver.wordPattern("abba", "dog dog dog dog")); // Output: false
    }
}
