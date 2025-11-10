from intbase import InterpreterBase, ErrorType
from brewparse import parse_program

NIL = object()

class Interpreter(InterpreterBase):

    def __init__(self, console_output=True, inp=None, trace_output=False):
        super().__init__(console_output, inp) 

    def run(self, program):

        # generate Abstract Syntax Tree based on program. second argument True to produce a diagram of the AST
        # starts on root node, which is program node
        self.ast = parse_program(program, False)

        # python stack for scoping. will be a list of dictionaries, where key = variable name and value = variable value
        # self.variable_map = []
        # self.variable_map.append({})

        # get main function
        main_node = self.get_main_from_program(self.ast)

        # run main function
        self.run_function(main_node, [])

     # given a program node, go through its list of functions to get the main function
    def get_main_from_program(self, program_node):

        for node in program_node.dict["functions"]:
            if node.get("name") == "main":
                return node
            
        # if you made it here, there is no main() function
        super().error(ErrorType.NAME_ERROR, "No main() function was found")


    # given a program node, go through its list of functions to get a function with a certain name
    def get_function_node(self, function_name, arg_count):

        for node in self.ast.get("functions"):
            if node.get("name") == function_name and len(node.dict["args"]) == arg_count:
                return node
            
        # if you made it here, there is no function with that name
        super().error(ErrorType.NAME_ERROR, "Function with this name was not found")
            

    # run a statement by checking if it's a variable definition, assignment, or function call, and calling its respective function
    def run_statement(self, statement_node, variable_map):

        elem_type = statement_node.elem_type

        # vardef case
        if elem_type == "vardef":
            self.run_statement_vardef(statement_node, variable_map)

        # assignment case
        elif elem_type == "=":
            self.run_statement_assignment(statement_node, variable_map)

        # function call case
        elif elem_type == "fcall":
            self.run_statement_fcall(statement_node, variable_map)

        # if statement case
        elif elem_type == "if":
            return self.run_statement_if(statement_node, variable_map)

        # while statement case
        elif elem_type == "while":
            return self.run_statement_while(statement_node, variable_map)

        # return statement case
        elif elem_type == "return":
            return self.run_statement_return(statement_node, variable_map)


    # if it's a variable definition statement, add it to the variable map
    def run_statement_vardef(self, statement_node, variable_map):

        var_name = statement_node.get("name")

        # if the variable name already exists, return error
        if var_name in variable_map:
            super().error(ErrorType.NAME_ERROR, "Variable defined more than once")

        # add new variable to the variable map, with initial value of None
        variable_map[var_name] = None


    # if it's an assignment statement, update variable map with new value
    def run_statement_assignment(self, statement_node, variable_map):

        var_name = statement_node.dict["var"]

        # if the variable name is not defined yet, it's an error
        if not var_name in variable_map:
            super().error(ErrorType.NAME_ERROR, "Variable name not defined")

        # compute new value
        new_value = self.evaluate_expression(statement_node.get("expression"), variable_map)

        # assign new value to variable
        variable_map[var_name] = new_value


    # if it's a function call, call that function and return its value
    def run_statement_fcall(self, statement_node, variable_map):
        return self.call_function(statement_node, variable_map)
    

    def run_statement_if(self, statement_node, variable_map):
        condition_answer = self.evaluate_expression(statement_node.get("condition"), variable_map)

        if type(condition_answer) != bool:
            super().error(ErrorType.TYPE_ERROR, "condition for if statement is not a bool")
        if condition_answer:
            for statement in statement_node.get("statements"):
                return_value = self.run_statement(statement, variable_map)
                if not return_value is None:
                    return return_value

        else:
            if statement_node.dict["else_statements"] == None:
                return None

            for statement in statement_node.dict["else_statements"]:
                return_value = self.run_statement(statement, variable_map)
                if return_value is not None and statement.elem_type != "fcall":
                    return return_value

        return None



    def run_statement_while(self, statement_node, variable_map):
        condition_answer = self.evaluate_expression(statement_node.dict["condition"], variable_map)
        if type(condition_answer) != bool:
            super().error(ErrorType.TYPE_ERROR, "condition for while statement is not a bool")

        while condition_answer:
            for statement in statement_node.dict["statements"]:
                return_value = self.run_statement(statement, variable_map)
                if return_value is not None:
                    return return_value

            condition_answer = self.evaluate_expression(statement_node.dict["condition"], variable_map)

        return None


    def run_statement_return(self, statement_node, variable_map):

        if statement_node.get("expression") is None:
            return NIL

        return_value = self.evaluate_expression(statement_node.dict["expression"], variable_map)
        return return_value




    # returns the value of the evaluated expression
    def evaluate_expression(self, expression_node, variable_map):
        
        elem_type = expression_node.elem_type

        if elem_type == "fcall":
            return self.call_function(expression_node, variable_map)

        elif elem_type == "qname":
            var_name = expression_node.dict["name"]
            return self.evaluate_expression_qname(var_name, variable_map)
        
        elif elem_type == "string":
            return expression_node.dict["val"]
        
        elif elem_type == "int":
            return expression_node.dict["val"]

        elif elem_type == "bool":
            return expression_node.dict["val"]
    
        elif elem_type == "nil":
            return NIL
        
        elif elem_type == "neg":
            op1 = self.evaluate_expression(expression_node.dict["op1"], variable_map)
            if (type(op1) != int):
                super().error(ErrorType.TYPE_ERROR, "negation operand is not an int")

            return -1 * op1
        
        elif elem_type == "!":
            op1 = self.evaluate_expression(expression_node.dict["op1"], variable_map)
            if (type(op1) != bool):
                super().error(ErrorType.TYPE_ERROR, "negation operand is not an int")

            return not op1
    
        else:

            op1 = self.evaluate_expression(expression_node.dict["op1"], variable_map)
            op2 = self.evaluate_expression(expression_node.dict["op2"], variable_map)

            return self.evaluate_expression_binaryoperator(elem_type, op1, op2)
    
    
    # return the result of the integer addition or subtraction
    def evaluate_expression_binaryoperator(self, elem_type, op1, op2):

        if elem_type == "+":
            # isinstance(x, int) will return true if x is a bool. so, also need to check that it's not a bool.
            if isinstance(op1, int) and isinstance(op2, int) and not isinstance(op1, bool) and not isinstance(op2, bool):
                return op1 + op2
            
            elif isinstance(op1, str) and isinstance(op2, str):
                return op1 + op2
            
            else:
                super().error(ErrorType.TYPE_ERROR, "+ operand are not both int or both string") 
    
        elif elem_type == "-":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "- operand is not an int") 

            return op1 - op2
        
        elif elem_type == "*":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "* operand is not an int") 

            return op1 * op2
        
        elif elem_type == "/":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "/ operand is not an int") 

            return op1 // op2
        
        elif elem_type == "<":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "< operand is not an int") 

            return op1 < op2
        
        elif elem_type == "<=":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "<= operand is not an int") 

            return op1 <= op2
        
        elif elem_type == ">":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "> operand is not an int") 

            return op1 > op2
        
        elif elem_type == ">=":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, ">= operand is not an int") 

            return op1 >= op2
        
        elif elem_type == "==":

            if (op1 is NIL and op2 is NIL):
                return True
            if (op1 is NIL or op2 is NIL):
                return False

            if type(op1) != type(op2):
                return False
                # super().error(ErrorType.TYPE_ERROR, "== operands do not have the same types") 

            return op1 == op2
        
        elif elem_type == "!=":

            if (op1 is NIL and op2 is NIL):
                return False
            if (op1 is NIL or op2 is NIL):
                return True

            if type(op1) != type(op2):
                return True
                #super().error(ErrorType.TYPE_ERROR, "!= operands do not have the same types") 

            return op1 != op2
        
        elif elem_type == "&&":
            if not isinstance(op1, bool) or not isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "&& operands are not bool") 

            return op1 and op2
        
        elif elem_type == "||":
            if not isinstance(op1, bool) or not isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "|| operands are not bool") 

            return op1 or op2


    # return the value of this variable
    def evaluate_expression_qname(self, var_name, variable_map):

        if not var_name in variable_map or variable_map[var_name] == None:
            super().error(ErrorType.NAME_ERROR, "Variable name not defined")

        return variable_map[var_name]
    

    def run_function(self, function_node, args):
        variable_map = dict()

        # initialize variable map with parameters
        for i in range(0, len(function_node.get("args"))):
            variable_map[function_node.get("args")[i].get("name")] = args[i]

        for statement_node in function_node.get("statements"):
            return_value = self.run_statement(statement_node, variable_map)
            if return_value is not None:
                return return_value
    
        return NIL

    # given a function node, call a function, and return its value. if the function has no return type, then return None.
    def call_function(self, expression_node, variable_map):

        function_name = expression_node.dict["name"]

        if function_name == "print":
            return self.custom_function_print(expression_node, variable_map)

        elif function_name == "inputi":
            
            return self.custom_function_inputi(expression_node, variable_map)
        
        elif function_name == "inputs":
            
            return self.custom_function_inputs(expression_node, variable_map)


        # calling a user-given function

        args_list = []
        for exp in expression_node.get("args"):
            args_list.append(self.evaluate_expression(exp, variable_map))

        function_node = self.get_function_node(function_name, len(expression_node.dict["args"]))
        return self.run_function(function_node, args_list)
    

    def custom_function_print(self, print_node, variable_map):

        print_string = ""

        for i in print_node.dict["args"]:

            string_part = self.evaluate_expression(i, variable_map)

            if (string_part is NIL):
                return NIL

            # if it's a bool (stored as True or False in python), we want to print it out in lowercase as true or false
            if (isinstance(string_part, bool)): 
                print_string += str(string_part).lower()

            # otherwise, just print out the normal string version
            else:
                print_string += str(string_part)
        
        super().output(print_string)

        return NIL

    
    def custom_function_inputi(self, inputi_node, variable_map):

        # if there is more than 1 prompt, it's undefined behavior, so throw error
        if len(inputi_node.dict["args"]) > 1:
            super().error(ErrorType.NAME_ERROR, "No inputi() function found that takes > 1 parameter")

        # if there is 1 prompt, print it out
        if len(inputi_node.dict["args"]) == 1:
            super().output(self.evaluate_expression(inputi_node.dict["args"][0], variable_map))
        
        user_input = super().get_input()

        return int(user_input)
    
    def custom_function_inputs(self, inputs_node, variable_map):

        # if there is more than 1 prompt, it's undefined behavior, so throw error
        if len(inputs_node.dict["args"]) > 1:
            super().error(ErrorType.NAME_ERROR, "No inputi() function found that takes > 1 parameter")

        # if there is 1 prompt, print it out
        if len(inputs_node.dict["args"]) == 1:
            super().output(self.evaluate_expression(inputs_node.dict["args"][0], variable_map))
        
        user_input = super().get_input()

        return str(user_input)


if __name__ == "__main__":
    program = """
def main() {
    var condition;
    condition = nil;
    while (condition) {
        print("I should not be printing!");
    }
}
            """
    interpreter = Interpreter()
    interpreter.run(program)
