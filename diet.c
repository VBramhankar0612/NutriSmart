#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct Food {
    char name[30];
    int calories;
    int protein;
    int fat;
    int fiber;
    int is_veg;    // 1 for veg, 0 for non-veg
    int meal_type; // 1: Breakfast, 2: Lunch, 3: Dinner
    float quantity;
    char unit[10];
    float ratio;
    int goal_value; // Dynamic value used to pack Knapsack properly
};

void sort(struct Food f[], int n) {
    for(int i = 0; i < n-1; i++) {
        for(int j = 0; j < n-i-1; j++) {
            if(f[j].ratio < f[j+1].ratio) {
                struct Food temp = f[j];
                f[j] = f[j+1];
                f[j+1] = temp;
            }
        }
    }
}

void fractionalKnapsack(struct Food f[], int n, int maxCalories) {
    float totalProtein = 0.0;
    
    if (n == 0) {
        printf("No foods available for this meal based on your preference.\n");
        return;
    }

    for(int i = 0; i < n; i++) {
        if(maxCalories >= f[i].calories) {
            printf("- %s (%.0f %s): %d kcal, %d g protein\n", f[i].name, f[i].quantity, f[i].unit, f[i].calories, f[i].protein);
            maxCalories -= f[i].calories;
            totalProtein += f[i].protein;
        } else if (maxCalories > 0) {
            float fraction = (float)maxCalories / f[i].calories;
            float actual_qty = f[i].quantity * fraction;
            printf("- %s (%.0f %s): %d kcal, %.1f g protein\n", f[i].name, actual_qty, f[i].unit, maxCalories, f[i].protein * fraction);
            totalProtein += f[i].protein * fraction;
            maxCalories = 0;
            break;
        }
    }
    printf("Total Protein for Meal: %.2f g\n", totalProtein);
}

void zeroOneKnapsack(struct Food f[], int n, int maxCalories) {
    if (n == 0) {
        printf("No foods available for this meal based on your preference.\n");
        return;
    }

    int dp[n+1][maxCalories+1];

    for(int i = 0; i <= n; i++) {
        for(int w = 0; w <= maxCalories; w++) {
            if(i == 0 || w == 0)
                dp[i][w] = 0;
            else if(f[i-1].calories <= w) {
                // We use dynamic goal_value to decide profit! 
                int include = f[i-1].goal_value + dp[i-1][w - f[i-1].calories];
                int exclude = dp[i-1][w];
                dp[i][w] = (include > exclude) ? include : exclude;
            } else {
                dp[i][w] = dp[i-1][w];
            }
        }
    }

    int totalProtein = 0; // we must manually calculate actual protein included
    
    int w = maxCalories;
    for(int i = n; i > 0 && w > 0; i--) {
        if(dp[i][w] != dp[i-1][w]) {
            printf("- %s (%.0f %s): %d kcal, %d g protein\n", f[i-1].name, f[i-1].quantity, f[i-1].unit, f[i-1].calories, f[i-1].protein);
            totalProtein += f[i-1].protein;
            w -= f[i-1].calories;
        }
    }
    printf("Total Protein for Meal: %d g\n", totalProtein);
}

int filterFoods(struct Food allFoods[], int totalFoods, struct Food filtered[], int mealType, int isVegRequired, char *bmiCategory) {
    int count = 0;
    for(int i = 0; i < totalFoods; i++) {
        if(allFoods[i].meal_type == mealType) {
            if(isVegRequired == 1 && allFoods[i].is_veg == 0) {
                continue; 
            }
            filtered[count] = allFoods[i];
            
            if (strcmp(bmiCategory, "Underweight") == 0) {
                filtered[count].goal_value = filtered[count].calories + (filtered[count].protein * 10);
                filtered[count].ratio = (float)filtered[count].goal_value / filtered[count].calories;
            } else if (strcmp(bmiCategory, "Overweight") == 0) {
                filtered[count].goal_value = filtered[count].protein * 10;
                filtered[count].ratio = (float)filtered[count].goal_value / filtered[count].calories;
            } else {
                int excess_fat = (filtered[count].fat > 8) ? (filtered[count].fat - 8) : 0;
                filtered[count].goal_value = (filtered[count].protein * 5) + (filtered[count].fiber * 5) - (excess_fat * 2);
                if (filtered[count].goal_value < 1) filtered[count].goal_value = 1;
                filtered[count].ratio = (float)filtered[count].goal_value / filtered[count].calories;
            }
            
            count++;
        }
    }
    return count;
}

int main(int argc, char *argv[]) {
    if(argc < 6) {
        printf("Usage: program <weight_kg> <height_cm> <veg|nonveg> <fractional|zeroone> <goal>\n");
        return 1;
    }

    float weight = atof(argv[1]);
    float height_cm = atof(argv[2]);
    char *diet_pref = argv[3];
    char *algo = argv[4];
    char *goal = argv[5];

    int is_veg_req = (strcmp(diet_pref, "veg") == 0) ? 1 : 0;

    float bmi = 0;
    char bmiCategory[20];
    int targetCalories;

    if (weight <= 0) {
        targetCalories = (int)height_cm; // height bypass parameter handles absolute target mode
        strcpy(bmiCategory, "Custom Target");
    } else {
        float height_m = height_cm / 100.0;
        bmi = weight / (height_m * height_m);
        
        if (bmi < 18.5) strcpy(bmiCategory, "Underweight");
        else if (bmi >= 18.5 && bmi < 25.0) strcpy(bmiCategory, "Normal");
        else strcpy(bmiCategory, "Overweight");

        // Dynamic Target Calories purely determined by mathematical TDEE & Goal Ruleset
        targetCalories = weight * 30; 
        
        if (strcmp(bmiCategory, "Overweight") == 0) {
            targetCalories -= 500; 
            if (targetCalories < 1200) targetCalories = 1200; 
        } else if (strcmp(bmiCategory, "Underweight") == 0) {
            targetCalories += 500; 
        }
    }

    printf("==========================================\n");
    printf("YOUR BMI RESULT: %.1f (%s)\n", bmi, bmiCategory);
    printf("TARGET DAILY CALORIES: %d kcal\n", targetCalories);
    printf("DIET PREFERENCE: %s\n", is_veg_req ? "Vegetarian" : "Non-Vegetarian");
    printf("==========================================\n\n");

    // Food Database with target serving size logic
    struct Food foods[] = {
        // Breakfast (Meal 1)
        {"Oats", 150, 5, 3, 4, 1, 1, 40, "g", 0, 0},
        {"Poha", 200, 4, 5, 2, 1, 1, 150, "g", 0, 0},
        {"Moong Dal Chilla", 180, 10, 4, 3, 1, 1, 100, "g", 0, 0},
        {"Milk", 120, 8, 5, 0, 1, 1, 200, "ml", 0, 0},
        {"Banana", 100, 1, 0, 3, 1, 1, 120, "g", 0, 0},
        {"Omelette", 150, 12, 10, 0, 0, 1, 100, "g", 0, 0},
        {"Boiled Egg", 70, 6, 5, 0, 0, 1, 50, "g", 0, 0},
        {"Idli", 120, 4, 1, 2, 1, 1, 100, "g", 0, 0},
        {"Plain Dosa", 150, 4, 3, 1, 1, 1, 100, "g", 0, 0},
        {"Upma", 180, 5, 6, 3, 1, 1, 150, "g", 0, 0},
        {"Aloo Paratha", 250, 6, 10, 4, 1, 1, 150, "g", 0, 0},
        {"Apple", 95, 0, 0, 4, 1, 1, 180, "g", 0, 0},
        {"Papaya", 60, 1, 0, 3, 1, 1, 150, "g", 0, 0},
        {"Almonds", 160, 6, 14, 3, 1, 1, 30, "g", 0, 0},
        {"Black Coffee", 5, 0, 0, 0, 1, 1, 250, "ml", 0, 0},
        {"Masala Tea", 80, 2, 3, 0, 1, 1, 150, "ml", 0, 0},
        {"Paneer Bhurji", 200, 15, 14, 1, 1, 1, 100, "g", 0, 0},

        // Lunch (Meal 2)
        {"Roti", 100, 3, 1, 3, 1, 2, 35, "g", 0, 0},
        {"Dal Tadka", 150, 9, 4, 5, 1, 2, 200, "g", 0, 0},
        {"Paneer Curry", 250, 14, 18, 1, 1, 2, 150, "g", 0, 0},
        {"Rice", 150, 3, 1, 1, 1, 2, 120, "g", 0, 0},
        {"Curd", 100, 4, 3, 0, 1, 2, 150, "g", 0, 0},
        {"Chicken Curry", 250, 20, 15, 0, 0, 2, 200, "g", 0, 0},
        {"Fish Fry", 200, 15, 12, 0, 0, 2, 150, "g", 0, 0},
        {"Mutton Rogan Josh", 300, 25, 20, 0, 0, 2, 200, "g", 0, 0},
        {"Rajma", 220, 12, 5, 8, 1, 2, 200, "g", 0, 0},
        {"Chole", 250, 10, 8, 9, 1, 2, 200, "g", 0, 0},
        {"Bhindi Masala", 120, 3, 6, 5, 1, 2, 150, "g", 0, 0},
        {"Aloo Gobi", 140, 4, 5, 4, 1, 2, 150, "g", 0, 0},
        {"Cucumber Salad", 30, 1, 0, 2, 1, 2, 200, "g", 0, 0},
        {"Buttermilk", 60, 3, 2, 0, 1, 2, 200, "ml", 0, 0},
        {"Soya Chunks Curry", 200, 20, 5, 5, 1, 2, 150, "g", 0, 0},
        {"Brown Rice", 170, 4, 2, 3, 1, 2, 150, "g", 0, 0},
        {"Palak Paneer", 230, 12, 18, 4, 1, 2, 200, "g", 0, 0},
        {"Egg Curry", 200, 12, 14, 1, 0, 2, 200, "g", 0, 0},
        {"Chicken Biryani", 350, 18, 12, 2, 0, 2, 250, "g", 0, 0},
        {"Mutton Biryani", 400, 20, 15, 2, 0, 2, 250, "g", 0, 0},
        {"Guava", 68, 2, 1, 5, 1, 2, 100, "g", 0, 0},
        {"Grapes", 70, 1, 0, 1, 1, 2, 100, "g", 0, 0},

        // Dinner (Meal 3)
        {"Mixed Veg", 120, 3, 5, 4, 1, 3, 150, "g", 0, 0},
        {"Roti", 100, 3, 1, 3, 1, 3, 35, "g", 0, 0},
        {"Tomato Soup", 80, 2, 2, 2, 1, 3, 200, "ml", 0, 0},
        {"Tofu", 150, 16, 8, 2, 1, 3, 100, "g", 0, 0},
        {"Grilled Chicken", 200, 25, 8, 0, 0, 3, 150, "g", 0, 0},
        {"Fish Curry", 180, 14, 10, 0, 0, 3, 180, "g", 0, 0},
        {"Lauki Sabzi", 80, 2, 3, 3, 1, 3, 150, "g", 0, 0},
        {"Baingan Bharta", 110, 3, 5, 6, 1, 3, 200, "g", 0, 0},
        {"Dal Makhani", 280, 10, 15, 6, 1, 3, 200, "g", 0, 0},
        {"Raita", 90, 4, 3, 1, 1, 3, 150, "g", 0, 0},
        {"Green Salad", 40, 2, 0, 3, 1, 3, 200, "g", 0, 0},
        {"Paneer Tikka", 220, 16, 14, 2, 1, 3, 150, "g", 0, 0},
        {"Chicken Tikka", 180, 22, 9, 0, 0, 3, 150, "g", 0, 0},
        {"Moong Dal Khichdi", 200, 8, 4, 5, 1, 3, 200, "g", 0, 0},
        {"Veg Pulao", 220, 5, 6, 4, 1, 3, 200, "g", 0, 0},
        {"Orange", 60, 1, 0, 3, 1, 3, 130, "g", 0, 0},
        {"Watermelon", 40, 1, 0, 1, 1, 3, 150, "g", 0, 0}
    };
    int totalFoods = sizeof(foods) / sizeof(foods[0]);

    // Split Calories: Breakfast 30%, Lunch 40%, Dinner 30%
    int calBreakfast = targetCalories * 0.3;
    int calLunch = targetCalories * 0.4;
    int calDinner = targetCalories * 0.3;

    int adjustedCalBreakfast = calBreakfast;
    int adjustedCalLunch = calLunch;
    int adjustedCalDinner = calDinner;

    if (strcmp(bmiCategory, "Underweight") == 0) {
        adjustedCalBreakfast *= 1.2;
        adjustedCalLunch *= 1.2;
        adjustedCalDinner *= 1.2;
    } else if (strcmp(bmiCategory, "Overweight") == 0) {
        adjustedCalBreakfast *= 0.9;
        adjustedCalLunch *= 0.9;
        adjustedCalDinner *= 0.9;
    }

    struct Food filtered[100];
    int n;

    // Breakfast
    printf("--- BREAKFAST (Target: ~%d kcal) ---\n", calBreakfast);
    n = filterFoods(foods, totalFoods, filtered, 1, is_veg_req, bmiCategory);
    if(strcmp(algo, "fractional") == 0) {
        sort(filtered, n);
        fractionalKnapsack(filtered, n, adjustedCalBreakfast);
    } else {
        zeroOneKnapsack(filtered, n, adjustedCalBreakfast);
    }
    printf("\n");

    // Lunch
    printf("--- LUNCH (Target: ~%d kcal) ---\n", calLunch);
    n = filterFoods(foods, totalFoods, filtered, 2, is_veg_req, bmiCategory);
    if(strcmp(algo, "fractional") == 0) {
        sort(filtered, n);
        fractionalKnapsack(filtered, n, adjustedCalLunch);
    } else {
        zeroOneKnapsack(filtered, n, adjustedCalLunch);
    }
    printf("\n");

    // Dinner
    printf("--- DINNER (Target: ~%d kcal) ---\n", calDinner);
    n = filterFoods(foods, totalFoods, filtered, 3, is_veg_req, bmiCategory);
    if(strcmp(algo, "fractional") == 0) {
        sort(filtered, n);
        fractionalKnapsack(filtered, n, adjustedCalDinner);
    } else {
        zeroOneKnapsack(filtered, n, adjustedCalDinner);
    }
    printf("\n");

    return 0;
}